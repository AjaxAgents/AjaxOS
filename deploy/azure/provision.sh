#!/usr/bin/env bash
# Put a new version of AjaxOS on Azure Container Apps, creating whatever is missing first.
#
# ELI5: GitHub runs this after every change to main. The first time, it builds the whole home for AjaxOS in the
# AjaxOS resource group: a Container Apps environment (the neighbourhood), a storage account with a file share
# (the filing cabinet where the database lives), and the container app itself (the house). Every later time it
# only swaps in the new image. Everything is "create if missing", so running it twice is harmless.
#
# Needs: az CLI signed in (GitHub does that with OIDC), and the image to deploy as the first argument.
#   deploy/azure/provision.sh ghcr.io/ajaxagents/ajaxos:<commit>
set -euo pipefail

IMAGE="${1:?usage: provision.sh <image>}"
RG="${AZ_RG:-AjaxOS}"
APP="${AZ_APP:-ajaxos}"
ENV_NAME="${AZ_ENV:-ajaxos-env}"
SHARE="ajaxos-data"
HERE="$(cd "$(dirname "$0")" && pwd)"

az config set extension.use_dynamic_install=yes_without_prompt --only-show-errors >/dev/null
az extension add --name containerapp --upgrade --only-show-errors >/dev/null

LOCATION=$(az group show --name "$RG" --query location --output tsv)
SUB_ID=$(az account show --query id --output tsv)
# A storage account name must be unique across all of Azure: derive a stable one from this subscription + group.
STORAGE="ajaxos$(printf '%s' "$SUB_ID/$RG" | sha1sum | cut -c1-12)"

echo "::group::Storage ($STORAGE / $SHARE)"
az storage account show --name "$STORAGE" --resource-group "$RG" --output none 2>/dev/null \
  || az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
       --sku Standard_LRS --kind StorageV2 --https-only true --min-tls-version TLS1_2 \
       --allow-blob-public-access false --output none
az storage share-rm show --storage-account "$STORAGE" --resource-group "$RG" --name "$SHARE" --output none 2>/dev/null \
  || az storage share-rm create --storage-account "$STORAGE" --resource-group "$RG" --name "$SHARE" --quota 5 --output none
echo "::endgroup::"

echo "::group::Container Apps environment ($ENV_NAME)"
az containerapp env show --name "$ENV_NAME" --resource-group "$RG" --output none 2>/dev/null \
  || az containerapp env create --name "$ENV_NAME" --resource-group "$RG" --location "$LOCATION" \
       --logs-destination none --output none
KEY=$(az storage account keys list --account-name "$STORAGE" --resource-group "$RG" --query "[0].value" --output tsv)
echo "::add-mask::$KEY"
az containerapp env storage set --name "$ENV_NAME" --resource-group "$RG" --storage-name ajaxosdata \
  --azure-file-account-name "$STORAGE" --azure-file-account-key "$KEY" --azure-file-share-name "$SHARE" \
  --access-mode ReadWrite --output none
echo "::endgroup::"

echo "::group::Container app ($APP)"
if az containerapp show --name "$APP" --resource-group "$RG" --output none 2>/dev/null; then
  STATE=$(az containerapp show --name "$APP" --resource-group "$RG" --query properties.runningStatus --output tsv)
  if [ "$STATE" = "Stopped" ] || [ "$STATE" = "Stopping" ]; then
    # The spend cap (spend-cap.sh) switched the site off for the rest of the month. Deploying would start it again
    # and spend money, so leave it off; the next deploy after it's back on (the 1st, or by hand) brings it up to date.
    MSG="AjaxOS is switched off (spend cap or by hand), so $IMAGE was not deployed. Start the app in Azure, then re-run this workflow."
    echo "::warning::$MSG"
    [ -n "${GITHUB_STEP_SUMMARY:-}" ] && echo "### $MSG" >> "$GITHUB_STEP_SUMMARY"
    exit 0
  fi
  az containerapp update --name "$APP" --resource-group "$RG" --image "$IMAGE" --output none
else
  ENV_ID=$(az containerapp env show --name "$ENV_NAME" --resource-group "$RG" --query id --output tsv)
  SESSION_KEY=$(openssl rand -hex 32)  # signs sign-in cookies; made here, kept only as an Azure secret
  echo "::add-mask::$SESSION_KEY"
  SPEC=$(mktemp --suffix .yaml)
  sed -e "s|__LOCATION__|$LOCATION|" -e "s|__ENVIRONMENT_ID__|$ENV_ID|" -e "s|__IMAGE__|$IMAGE|" \
      -e "s|__SESSION_KEY__|$SESSION_KEY|" "$HERE/containerapp.yaml" > "$SPEC"
  az containerapp create --name "$APP" --resource-group "$RG" --yaml "$SPEC" --output none
  rm -f "$SPEC"
fi
echo "::endgroup::"

FQDN=$(az containerapp show --name "$APP" --resource-group "$RG" --query properties.configuration.ingress.fqdn --output tsv)
echo "AjaxOS is at https://$FQDN"
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  echo "### AjaxOS is live at https://$FQDN" >> "$GITHUB_STEP_SUMMARY"
fi
