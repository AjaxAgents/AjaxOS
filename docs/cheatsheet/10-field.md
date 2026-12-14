<!-- summary: the superintendent's day: daily logs, the delivery gate board, inspections and AHJ portals -->
<!-- tools: daily_log, deliveries, inspections, ahj_directory -->
## Field tools

### Daily Log

[The Daily Log](@ajaxos/static/js/views/daily_log.js:render) is the superintendent's record of one day on site. Pick a
day from the strip along the top (green submitted, amber draft, red missing), then fill in the weather, who was on
site (manpower), notes, safety notes and delays.

Everything another tool already knows is filled in for you. [get_log](@ajaxos/api/field.py:get_log) adds the day's
deliveries, inspections and the activities the schedule says were in progress, so nobody types the same thing twice.
Saving goes through [save_log](@ajaxos/api/field.py:save_log); each crew line is a
[ManpowerEntry](@ajaxos/models.py:ManpowerEntry). The status report checks that a log was filed every working day
(rule FLD-1).

### Deliveries: the gate board

[The Deliveries page](@ajaxos/static/js/views/deliveries.js:render) is a board: each column a gate, each row an hour the
gate is open, each booked truck a card (green approved, amber needs review, grey arrived).

Booking runs the **Granted delivery rules** (ported from the Granted gate-control app) as you type, through
[check_delivery](@ajaxos/api/field.py:check_delivery). The rules are in [evaluate](@ajaxos/services/deliveries.py:evaluate),
with each site's settings in [SiteRules](@ajaxos/services/deliveries.py:SiteRules) (48 hours' notice, gate hours, trucks per
slot, maximum pallets). Every rule is checked, so a rejection lists *all* the problems at once. R rules reject; F rules
(F01 early with a reason, F02 an unusually big load, F03 a repeat booking) send the request to review instead:

| Rule | Checks |
| --- | --- |
| R01 | All required information is there: company, material, gate, contact name and a 10-digit phone. |
| R03 | The delivery is for an activity in the six-week look-ahead ([_lookahead](@ajaxos/api/field.py:_lookahead)). |
| R05 | At least 48 hours' notice. |
| R06 | The gate is open that day and hour. |
| R07 | The time slot still has room for another truck. |
| R09 | It arrives before the activity it feeds finishes. |
| R10 | It arrives no more than 7 days before install. With a reason it goes to a project admin for review instead (F01). |

[book_delivery](@ajaxos/api/field.py:book_delivery) runs the same rules on the server (never trusting the browser's check)
and saves the verdict as the delivery's status. [set_delivery_status](@ajaxos/api/field.py:set_delivery_status) approves,
rejects or marks a truck arrived.

### Inspections

Before work gets covered up (drywall over pipes, concrete over rebar), the city inspector has to sign it off.
[The Inspections page](@ajaxos/static/js/views/inspections.js:render) lists what's coming up and what passed or failed,
each with a one-click link to the jurisdiction's own portal, which is still where the official request is made.

[list_inspections](@ajaxos/api/field.py:list_inspections) adds the activity each inspection holds up and the portal link.
[create_inspection](@ajaxos/api/field.py:create_inspection) defaults to the building department this job already uses;
[update_inspection](@ajaxos/api/field.py:update_inspection) records requests, dates and results.

### AHJ Portals

An **AHJ** ("Authority Having Jurisdiction") is the building department. Each has its own website for requesting
inspections. [The AHJ Portals page](@ajaxos/static/js/views/ahj.js:render) keeps every link in one place instead of
everyone's bookmarks. People who manage inspections can fix a link with [update_ahj](@ajaxos/api/field.py:update_ahj),
which only accepts `https://` addresses so nobody can slip in a dangerous link.
