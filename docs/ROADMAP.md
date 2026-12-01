# Roadmap

What exists today is the **backbone**: the data model, the rules engines, the permissioned API, and a working,
customizable website on demo data. Next, in rough order of value.

## 1. Real data in (connectors)
- **Procore** - finish field mappings against a sandbox company (submittals, RFIs, daily logs: manpower/notes/weather,
  directory, drawings/photos metadata). Create a Developer Managed Service Account and grant tool permissions.
- **Primavera P6 EPPM** - confirm the instance URL, auth flow and field names; schedule nightly + on-demand pulls.
  Write progress back (with scheduler approval) so field updates reach the master schedule.
- **CMiC** - confirm licensed APIs / exports. Fix BGI's request so the export carries the right fields, then read it
  here (`connectors/cmic.py`). Budget, commitments, change orders, billing periods.
- **Outbuild** - confirm API access for teams that schedule there.
- Background sync jobs + "last synced" everywhere; conflict rules (source system wins unless edited in AjaxOS).

## 2. Sign-in and deployment
- Microsoft Entra ID single sign-on; Entra groups -> AjaxOS roles; per-project membership synced from Procore.
- Azure App Service + Azure SQL/Postgres + Key Vault (Granted's Bicep/one-command setup is a template).
- Nightly backups, monitoring, and an uptime check.

## 3. Bring the existing Ajax tools in
- **Ajax Submittal Manager** - "Pre-review" button on Submittals runs the cross-examined spec review and returns the
  Bluebeam-ready PDF + notes, attached to the submittal (it's already Python/FastAPI - mount it as a service).
- **Granted** - gate passes (QR), contractor self-booking, the gate scanner and notifications on top of the
  Deliveries rules already ported here.
- **BGI** - retire the standalone EXE once the CMiC connector feeds the Underbilling page.

## 4. Reports that write themselves
- Monthly Status Report generated on the 1st business day, saved as a snapshot and emailed as PDF.
- Portfolio pack for executives (all jobs, one PDF).
- Narrative summaries drafted by Claude from the validated numbers (clearly labelled, numbers never invented).

## 5. More tools (currently under construction in the menus)
Drawings, Specifications, Documents, Photos, Meetings, Punch List, Observations, Safety & Incidents, Timesheets,
Equipment, Commitments, Invoicing, Schedule Health (DCMA 14-point), Company Reports, change events.

## 6. Field-first
- Installable phone app (PWA) with offline daily logs and photo capture.
- Automatic weather from the nearest NWS station.
- AHJ inspection requests submitted automatically where the jurisdiction's portal allows it.

## Ideas worth discussing
- **Procurement log** generated from submittals + schedule (lead times, order-by dates) - the at-risk logic already exists.
- **Schedule what-if**: drag an activity in the Gantt and see the new finish before committing.
- **RFI-to-change-order trail**: link RFIs with cost impact to change events and the CMiC change order that results.
- **Superintendent morning brief**: today's deliveries, inspections, crews expected, weather, and overnight RFI answers.
