<!-- summary: the tools that are planned but not built yet, and the hazard tape -->
<!-- tools: company_reports, documents, drawings, specifications, photos, tasks, emails, meetings, punch_list, observations, transmittals, submittal_review, safety, timesheets, equipment, schedule_health, commitments, invoicing -->
## Tools on the way

Every tool AjaxOS will have is already in [the registry](@ajaxos/registry.py:TOOLS), even before it's built. Unbuilt
tools are marked `status="construction"`. They show up in the Tools menu so people can see what's coming, and opening one
shows a popup with yellow-and-black hazard tape: **Under Construction, Not Yet Implemented**, with what the tool will do
and where its data will come from.

- Any button anywhere can open that popup by carrying `data-uc="Feature name"`. One listener for the whole site, in
  [boot](@ajaxos/static/js/app.js:boot), catches the click and calls [underConstruction](@ajaxos/static/js/ui/overlay.js:underConstruction).
- Opening an unbuilt tool by link shows the same message as a full page ([construction.js](@ajaxos/static/js/views/construction.js:render)),
  so a shared link to a future tool still explains itself.

Planned tools include Documents, Drawings, Specifications, Photos, Meetings, Punch List, Safety, Timesheets, Schedule Health
(the DCMA 14-point checks), Commitments, Invoicing and the Submittal Pre-Review from the Ajax Submittal Manager. The order
is in [ROADMAP.md](@docs/ROADMAP.md).

To open a new tool: add its routes in `api/` with guards, add `static/js/views/<tool>.js` with a `render(ctx)`, map it in
[VIEWS](@ajaxos/static/js/app.js:VIEWS), flip its status to "live" in the registry, add tests, and write its chapter here.
