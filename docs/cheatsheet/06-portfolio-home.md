<!-- summary: the company's front page and each project's customizable dashboard -->
<!-- tools: portfolio, home -->
## Portfolio and Project Home

### Portfolio: every job on one screen

The Portfolio is the company's front page ([portfolio.js](@ajaxos/static/js/views/portfolio.js:render)). Company
totals sit along the top, then one [card per project](@ajaxos/static/js/views/portfolio.js:card): how far along
it is against the plan, whether it will finish on time, and (if you're allowed to see money) whether it's heading
over budget. Switch to [the table view](@ajaxos/static/js/views/portfolio.js:drawTable) to sort and filter; your
choice is remembered.

The cards come from [list_projects](@ajaxos/api/projects.py:list_projects), which returns only projects you can see,
each built by [project_card](@ajaxos/api/projects.py:project_card). That function also leaves out the money for roles
without Budget access. The coloured dot is the project's health, drawn by
[healthDot](@ajaxos/static/js/shell/shell.js:healthDot): green on track, amber at risk, red behind. The health
verdict itself comes from [the status report's traffic light](@ajaxos/services/status_report.py:health).

### Project Home: your own dashboard

Each project opens on [Project Home](@ajaxos/static/js/views/home.js:render): a banner saying how the job is doing,
then a grid of **widgets** (small cards like "Next 3 weeks", "Deliveries today", "Cost curve").

- Every widget is described once in [WIDGETS](@ajaxos/static/js/views/home.js:WIDGETS): its title, icon, which tool
  it needs (so you never see a widget for a tool you can't open), and how it draws itself.
- Each role starts with a sensible layout from [DEFAULTS](@ajaxos/static/js/views/home.js:DEFAULTS). A
  superintendent starts with the look-ahead, weather and deliveries; an executive with the cost curve and budget.
- Press **Customize** to drag widgets around with [sortable](@ajaxos/static/js/ui/dnd.js:sortable), resize them,
  remove them, or add more from the gallery. The layout is saved as one of your
  [preferences](@ajaxos/static/js/core/store.js:setPref), so it's yours on every computer.
- A widget added to AjaxOS later is shown to each person once if their role's default has it
  ([INTRODUCED](@ajaxos/static/js/views/home.js:INTRODUCED)); after that it's theirs to keep or remove.

The "Recent activity" widget reads the project's [feed](@ajaxos/api/projects.py:feed), which is built from the records
themselves (new RFIs, approved submittals, deliveries...), newest first.

To add a widget: add an entry to `WIDGETS`, and optionally to `DEFAULTS` for the roles that should get it.
