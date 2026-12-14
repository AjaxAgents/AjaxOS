<!-- summary: the monthly deliverables checklist per project, its history and the regional view -->
<!-- tools: scorecard -->
## Monthly Scorecard

Every month each project owes the region a set of deliverables: the schedule update, the cost review, the submittal and
RFI health report, the client report and so on. [The Monthly Scorecard](@ajaxos/static/js/views/scorecard.js:render) is
that checklist, one per project per month.

### What you see

- **This month:** [the checklist by category](@ajaxos/static/js/views/scorecard.js:render.drawItems). Tick an item once the
  team has checked it exists, move its due date, or leave a note or link. Each change saves through
  [update_entry](@ajaxos/api/scorecard.py:update_entry), recording who and when.
- **History:** [how past months ended](@ajaxos/static/js/views/scorecard.js:render.drawHistory) for this project.
- **Regional:** [every project side by side](@ajaxos/static/js/views/scorecard.js:render.drawRegional) for the month, from
  [regional](@ajaxos/api/scorecard.py:regional), with a CSV export.

### The rules

The items come from [DEFAULT_ITEMS](@ajaxos/services/scorecard.py:DEFAULT_ITEMS), loaded the first time by
[ensure_items](@ajaxos/services/scorecard.py:ensure_items). Executives and admins can add or retire items for everyone
([add_item](@ajaxos/api/scorecard.py:add_item)).

- **SC-1** [due_date](@ajaxos/services/scorecard.py:due_date): an item's due date is its day of the month (moved to the
  month's last day if the month is shorter), unless the team set another date.
- **SC-2** [status](@ajaxos/services/scorecard.py:status): Complete when ticked, otherwise Pending, or Overdue once the due
  date has passed.
- **SC-3** [stats](@ajaxos/services/scorecard.py:stats): the score is the share of items done.

AjaxOS also looks for **evidence** in its own data that an item was done that month, like a saved health review or a
status-report snapshot ([evidence](@ajaxos/services/scorecard.py:evidence)). It shows as a hint, but it never ticks an
item for you: a person confirms it.
