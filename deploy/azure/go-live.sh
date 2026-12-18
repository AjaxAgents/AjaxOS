#!/usr/bin/env bash
# Switch the Azure AjaxOS from demo data to live mode: a fresh, empty database and real administrators.
#
# ELI5: until now the site ran on made-up demo data that anyone could sign in to with the published demo password.
# This turns demo mode off and points AjaxOS at a NEW database file (the demo one is left untouched next to it), so
# nothing made-up comes along. The email addresses you give become administrators with no password yet. Each sets
# their own password once, on the sign-in page ("First time here? Use a setup code"), with a one-time setup code that
# this script makes and keeps only as an Azure secret: it is never printed, and nobody else sees it.
# Old demo sign-ins stop working at once (their sessions live in the demo database).
#
# Run in Azure Cloud Shell:
#   bash go-live.sh you@ajaxbuilding.com [second.admin@ajaxbuilding.com ...]
# Then read the setup code yourself (only you, in your own Cloud Shell):
#   az containerapp secret show --name ajaxos --resource-group AjaxOS --secret-name setup-code --query value --output tsv
# Back to the demo later:  az containerapp update -n ajaxos -g AjaxOS --set-env-vars AJAXOS_DEMO_MODE=1 AJAXOS_DATABASE_URL=sqlite:////data/ajaxos.db
set -euo pipefail

[ $# -ge 1 ] || { echo "usage: go-live.sh admin@company.com [more admins...]" >&2; exit 1; }
RG="${RG:-AjaxOS}"
APP="${APP:-ajaxos}"
DB="${DB:-sqlite:////data/ajaxos-live.db}"
DOMAINS="${DOMAINS:-ajaxbuildingcompany.com,ajaxbuilding.com}"
ADMINS=$(IFS=,; echo "$*" | tr '[:upper:]' '[:lower:]')

# A setup code in the same easy-to-read style AjaxOS uses (no 0/O or 1/I/L), e.g. K7QM-2XRA-9DPW.
CODE=$(python3 -c "import secrets; a='ABCDEFGHJKMNPQRSTUVWXYZ23456789'; c=''.join(secrets.choice(a) for _ in range(12)); print('-'.join(c[i:i+4] for i in (0,4,8)))")

echo "1/2  Saving a new one-time setup code as the secret 'setup-code' (not shown)..."
az containerapp secret set --name "$APP" --resource-group "$RG" --secrets "setup-code=$CODE" --output none
unset CODE

echo "2/2  Turning demo mode off, with a fresh database and administrators: $ADMINS"
az containerapp update --name "$APP" --resource-group "$RG" --output none --set-env-vars \
  AJAXOS_DEMO_MODE=0 "AJAXOS_DATABASE_URL=$DB" "AJAXOS_ADMIN_EMAILS=$ADMINS" \
  "AJAXOS_CMIC_EMAIL_DOMAINS=$DOMAINS" AJAXOS_SETUP_CODE=secretref:setup-code

FQDN=$(az containerapp show --name "$APP" --resource-group "$RG" --query properties.configuration.ingress.fqdn --output tsv)
echo
echo "Live mode is on at https://$FQDN"
echo "Read your setup code (only you should run this):"
echo "  az containerapp secret show --name $APP --resource-group $RG --secret-name setup-code --query value --output tsv"
echo "Then on the sign-in page choose 'First time here? Use a setup code'."
