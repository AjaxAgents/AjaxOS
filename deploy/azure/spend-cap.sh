#!/usr/bin/env bash
# Keep the AjaxOS site under a monthly budget: email warnings, and switch the site OFF before the budget runs out.
#
# ELI5: Azure budgets only send emails - they never stop anything by themselves. So this adds a small "off switch":
#   - a monthly budget on the AjaxOS resource group (default $15) that emails you at 50%, and when the month looks
#     like it will go over;
#   - at STOP_AT percent (default 80%, $12) the budget also rings an "action group", which calls a tiny Logic App
#     that STOPS the container apps (the site, and the demo site if there is one). A stopped app costs nothing;
#   - a second Logic App starts it again at the start of each month, when the budget resets (on the 1st at 00:10,
#     06:10, 12:10 and 18:10 UTC: starting a running app changes nothing, and the extra tries cover a busy moment or a
#     late alert from the month before).
# The Logic Apps may only stop/start this one app (a custom role with just those two permissions), nothing else.
# Azure's cost figures run 8-24 hours behind, which is why it stops at 80% and not 100%: the gap covers the delay.
#
# Run once in Azure Cloud Shell (safe to run again: everything is "create or update"):
#   bash spend-cap.sh                      # $15 a month, stop at 80%
#   LIMIT=25 STOP_AT=70 bash spend-cap.sh  # other numbers
#   bash spend-cap.sh --test               # also flip the switch once (stop, then start) to prove it works
# To keep the site off for good, disable the "ajaxos-start" Logic App in the portal.
set -euo pipefail

RG="${RG:-AjaxOS}"
APP="${APP:-ajaxos}"            # the main site (the --test watches this one)
EXTRA_APPS="${EXTRA_APPS:-ajaxos-demo}"  # other apps the switches also stop and start, when they exist
LIMIT="${LIMIT:-15}"
STOP_AT="${STOP_AT:-80}"
ROLE="AjaxOS site switch"
ARM="https://management.azure.com"

SUB_ID=$(az account show --query id --output tsv)
EMAIL="${EMAIL:-$(az account show --query user.name --output tsv)}"
EMAIL="${EMAIL##*#}"  # personal Microsoft accounts sign in as "live.com#you@example.com": keep just the address
LOCATION=$(az group show --name "$RG" --query location --output tsv)
RG_ID="/subscriptions/$SUB_ID/resourceGroups/$RG"
APP_ID="$RG_ID/providers/Microsoft.App/containerApps/$APP"
az resource show --ids "$APP_ID" --output none  # stop here if the main app isn't there yet
APP_IDS="$APP_ID"
for extra in $EXTRA_APPS; do
  if az resource show --ids "$RG_ID/providers/Microsoft.App/containerApps/$extra" --output none 2>/dev/null; then
    APP_IDS="$APP_IDS $RG_ID/providers/Microsoft.App/containerApps/$extra"
  fi
done
echo "Apps on the switch: $(for id in $APP_IDS; do printf '%s ' "${id##*/}"; done)"
# The newest non-preview Container Apps API version (it has the start and stop actions).
APP_API=$(az provider show --namespace Microsoft.App \
  --query "resourceTypes[?resourceType=='containerApps'] | [0].apiVersions | [?!contains(@, 'preview')] | [0]" --output tsv)

echo "1/5  Switching on Logic Apps and alerts..."
for ns in Microsoft.Logic Microsoft.Insights Microsoft.Consumption; do
  az provider register --namespace "$ns" --wait --only-show-errors
done

echo "2/5  A role that can only start and stop container apps in $RG..."
ROLE_JSON=$(cat <<JSON
{"Name": "$ROLE", "IsCustom": true,
 "Description": "Start and stop the AjaxOS container app (used by the AjaxOS spend cap). Nothing else.",
 "Actions": ["Microsoft.App/containerApps/read", "Microsoft.App/containerApps/stop/action", "Microsoft.App/containerApps/start/action"],
 "NotActions": [], "AssignableScopes": ["$RG_ID"]}
JSON
)
az role definition list --custom-role-only true --name "$ROLE" --query "[0].id" --output tsv | grep -q . \
  || az role definition create --role-definition "$ROLE_JSON" --output none

# make_switch <workflow name> <trigger json> <stop|start>: a Logic App that calls stop or start on every app, side by side.
make_switch() {
  local body actions="" id name
  for id in $APP_IDS; do
    name=$(printf '%s' "${id##*/}" | tr -c 'A-Za-z0-9\n' '_')
    actions="$actions${actions:+, }\"$3_$name\": {\"type\": \"Http\", \"runAfter\": {}, \"operationOptions\": \"DisableAsyncPattern\",
     \"inputs\": {\"method\": \"POST\", \"uri\": \"$ARM$id/$3?api-version=$APP_API\",
                \"authentication\": {\"type\": \"ManagedServiceIdentity\", \"audience\": \"$ARM/\"}}}"
  done
  body=$(cat <<JSON
{"location": "$LOCATION", "identity": {"type": "SystemAssigned"},
 "properties": {"state": "Enabled", "definition": {
   "\$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
   "contentVersion": "1.0.0.0",
   "triggers": $2,
   "actions": {$actions},
   "outputs": {}}}}
JSON
)
  az rest --method put --url "$ARM$RG_ID/providers/Microsoft.Logic/workflows/$1?api-version=2019-05-01" \
    --body "$body" --query identity.principalId --output tsv
}

# allow <principal id>: give a Logic App's identity the switch role on each app (retrying while Azure catches up).
allow() {
  local id
  for id in $APP_IDS; do allow_on "$1" "$id"; done
}

# allow_on <principal id> <app id>: the role on one app, unless it's already there.
allow_on() {
  for _ in $(seq 1 24); do
    if az role assignment list --assignee "$1" --scope "$2" --role "$ROLE" --query "[0].id" --output tsv 2>/dev/null | grep -q .; then
      return 0
    fi
    az role assignment create --assignee-object-id "$1" --assignee-principal-type ServicePrincipal \
      --role "$ROLE" --scope "$2" --output none 2>/dev/null && return 0
    sleep 10
  done
  echo "Could not give the Logic App its role on ${2##*/}. Run this script again in a few minutes." >&2
  return 1
}

echo "3/5  The off switch (ajaxos-stop) and the monthly on switch (ajaxos-start)..."
STOP_PID=$(make_switch ajaxos-stop '{"budget_alert": {"type": "Request", "kind": "Http", "inputs": {"schema": {}}}}' stop)
START_PID=$(make_switch ajaxos-start '{"first_of_month": {"type": "Recurrence", "recurrence": {"frequency": "Month", "interval": 1,
  "timeZone": "UTC", "schedule": {"monthDays": [1], "hours": [0, 6, 12, 18], "minutes": [10]}}}}' start)
allow "$STOP_PID"
allow "$START_PID"
STOP_WF="$RG_ID/providers/Microsoft.Logic/workflows/ajaxos-stop"
CALLBACK=$(az rest --method post --url "$ARM$STOP_WF/triggers/budget_alert/listCallbackUrl?api-version=2019-05-01" --query value --output tsv)

echo "4/5  The action group the budget rings (ajaxos-spend-cap)..."
AG_BODY=$(cat <<JSON
{"location": "Global", "properties": {"groupShortName": "ajaxoscap", "enabled": true,
  "logicAppReceivers": [{"name": "stop-site", "resourceId": "$STOP_WF", "callbackUrl": "$CALLBACK", "useCommonAlertSchema": false}]}}
JSON
)
AG_ID=$(az rest --method put --url "$ARM$RG_ID/providers/Microsoft.Insights/actionGroups/ajaxos-spend-cap?api-version=2023-01-01" \
  --body "$AG_BODY" --query id --output tsv)

echo "5/5  The monthly budget: \$$LIMIT, email at 50% and on a forecast overrun, site off at $STOP_AT%..."
START=$(date -u +%Y-%m-01T00:00:00Z)
END=$(date -u -d "$(date -u +%Y-%m-01) +10 years" +%Y-%m-01T00:00:00Z)
TO="\"contactEmails\": [\"$EMAIL\"], \"contactRoles\": [\"Owner\"]"
BUDGET=$(cat <<JSON
{"properties": {"category": "Cost", "amount": $LIMIT, "timeGrain": "Monthly",
  "timePeriod": {"startDate": "$START", "endDate": "$END"},
  "notifications": {
    "warn_at_50": {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": 50, "thresholdType": "Actual", $TO},
    "site_off_at_$STOP_AT": {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": $STOP_AT, "thresholdType": "Actual", $TO,
                     "contactGroups": ["$AG_ID"]},
    "forecast_over_100": {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": 100, "thresholdType": "Forecasted", $TO}}}}
JSON
)
az rest --method put --url "$ARM$RG_ID/providers/Microsoft.Consumption/budgets/ajaxos-monthly?api-version=2023-05-01" \
  --body "$BUDGET" --output none

echo
echo "Done. Budget 'ajaxos-monthly' on $RG: \$$LIMIT a month. Emails go to $EMAIL and the subscription owners."
echo "At $STOP_AT% the site switches itself off; it switches back on on the 1st of each month (from 00:10 UTC)."

if [ "${1:-}" = "--test" ]; then
  # "Running/Succeeded": the running state, and whether Azure has finished the last change (it refuses a new one before).
  state() { az containerapp show --name "$APP" --resource-group "$RG" --query "join('/', [properties.runningStatus, properties.provisioningState])" --output tsv; }
  # Wait for the app to reach "$1/Succeeded", but never more than about two minutes, then report whatever it is.
  settle() { local end=$((SECONDS + 120)); while [ $SECONDS -lt $end ]; do [ "$(state)" = "$1/Succeeded" ] && return 0; sleep 6; done
             echo "  (still changing after 2 minutes; check later with: az containerapp show -n $APP -g $RG --query properties.runningStatus)"; return 1; }
  echo
  echo "Test: pressing the off switch the way the budget would..."
  curl -fsS -X POST -H "Content-Type: application/json" -d '{}' "$CALLBACK" >/dev/null
  sleep 20  # the Logic App answers at once and acts a moment later; give it time to begin before watching
  settle Stopped || true
  echo "  app is now: $(state)"
  echo "Test: pressing the monthly on switch..."
  az rest --method post --url "$ARM$RG_ID/providers/Microsoft.Logic/workflows/ajaxos-start/triggers/first_of_month/run?api-version=2019-05-01" --output none
  sleep 20
  settle Running || true
  echo "  app is now: $(state)"
fi
