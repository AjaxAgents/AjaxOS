#!/usr/bin/env bash
# One-time Azure setup so GitHub can deploy AjaxOS. Run it once in Azure Cloud Shell (the >_ button in the portal).
#
# ELI5: GitHub needs a key to your Azure to put new versions of AjaxOS there. This makes a "robot" identity
# (a user-assigned managed identity) that GitHub may act as, but only when the request really comes from the
# main branch of AjaxAgents/AjaxOS (GitHub proves that with a signed token, so there is no password to steal).
# The robot may only touch the AjaxOS resource group. It also switches on the Azure services the app uses.
#
# Safe to run twice: everything here is "create if missing".
#   bash setup-access.sh            (defaults: resource group AjaxOS in East US 2)
#   RG=MyGroup LOCATION=centralus bash setup-access.sh
set -euo pipefail

RG="${RG:-AjaxOS}"
LOCATION="${LOCATION:-eastus2}"
REPO="${REPO:-AjaxAgents/AjaxOS}"
IDENTITY="${IDENTITY:-ajaxos-github}"

echo "1/5  Switching on the Azure services AjaxOS uses (Container Apps, Storage, identities)..."
for ns in Microsoft.App Microsoft.Storage Microsoft.ManagedIdentity Microsoft.OperationalInsights; do
  az provider register --namespace "$ns" --only-show-errors >/dev/null
done
az provider register --namespace Microsoft.App --wait --only-show-errors

echo "2/5  Resource group $RG..."
az group show --name "$RG" --output none 2>/dev/null || az group create --name "$RG" --location "$LOCATION" --output none

echo "3/5  Robot identity $IDENTITY..."
az identity show --resource-group "$RG" --name "$IDENTITY" --output none 2>/dev/null \
  || az identity create --resource-group "$RG" --name "$IDENTITY" --location "$LOCATION" --output none
PRINCIPAL_ID=$(az identity show --resource-group "$RG" --name "$IDENTITY" --query principalId --output tsv)

echo "4/5  Letting GitHub ($REPO, main branch only) sign in as it..."
# GitHub names the repository in its sign-in token either as owner/repo or, newer, with their fixed account
# numbers (owner@123/repo@456, so a renamed or re-created repository can't inherit the access). Trust both forms,
# for this one repository's main branch only. The numbers come from GitHub's public API.
REPO_IDS=$(curl -fsSL "https://api.github.com/repos/${REPO}" \
  | python3 -c 'import json,sys; r=json.load(sys.stdin); o=r["owner"]; print("%s@%s/%s@%s" % (o["login"], o["id"], r["name"], r["id"]))')
add_subject() {  # add_subject <credential name> <subject>
  az identity federated-credential show --resource-group "$RG" --identity-name "$IDENTITY" --name "$1" --output none 2>/dev/null \
    || az identity federated-credential create --resource-group "$RG" --identity-name "$IDENTITY" --name "$1" \
         --issuer https://token.actions.githubusercontent.com --subject "$2" \
         --audiences api://AzureADTokenExchange --output none
}
add_subject github-main "repo:${REPO}:ref:refs/heads/main"
add_subject github-main-ids "repo:${REPO_IDS}:ref:refs/heads/main"

echo "5/5  Allowing it to manage the $RG resource group (and nothing else)..."
RG_ID=$(az group show --name "$RG" --query id --output tsv)
for attempt in 1 2 3 4 5 6; do  # a brand-new identity can take a minute to be visible to role assignments
  if az role assignment list --assignee "$PRINCIPAL_ID" --scope "$RG_ID" --role Contributor --query "[0].id" --output tsv 2>/dev/null | grep -q .; then
    break
  fi
  az role assignment create --assignee-object-id "$PRINCIPAL_ID" --assignee-principal-type ServicePrincipal \
       --role Contributor --scope "$RG_ID" --output none 2>/dev/null && break
  sleep 15
done
az role assignment list --assignee "$PRINCIPAL_ID" --scope "$RG_ID" --role Contributor --query "[0].id" --output tsv | grep -q . \
  || { echo "Could not give the identity access to $RG yet. Wait a minute and run this script again."; exit 1; }

echo
echo "Done. GitHub needs these three values (they are IDs, not passwords):"
echo "  AZURE_CLIENT_ID       $(az identity show --resource-group "$RG" --name "$IDENTITY" --query clientId --output tsv)"
echo "  AZURE_TENANT_ID       $(az account show --query tenantId --output tsv)"
echo "  AZURE_SUBSCRIPTION_ID $(az account show --query id --output tsv)"
