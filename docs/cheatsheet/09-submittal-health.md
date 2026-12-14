<!-- summary: which open submittals and RFIs threaten the work they feed, ranked by urgency -->
<!-- tools: submittal_health -->
## Submittal & RFI Health

This tool answers one question: **which open submittals and RFIs are going to hold up the work?** Every open item is
lined up against the date the work it feeds needs it, and the ones in trouble go to the top of a risk queue: Critical
first, soonest first, each with the reason.

### What you see

[The page](@ajaxos/static/js/views/submittal_health.js:render) shows a 0-100 **health index**, counts by severity, the
risk queue, and a trend line from saved reviews. Two settings change the maths and are remembered for you:

- **Look-ahead:** how far ahead to look (42 days by default).
- **Review allowance:** how many days the design team gets to review a submittal (14 by default).

["How it's scored"](@ajaxos/static/js/views/submittal_health.js:rulesDialog) explains each rule in plain words.

### The rules

The engine is [analyze](@ajaxos/services/submittal_health.py:analyze). For each open item it finds the activity it feeds
and that activity's start (the **need-by date**), then records any problem with [flag](@ajaxos/services/submittal_health.py:analyze.flag):

| Rule | Severity | Means |
| --- | --- | --- |
| SRH-1 | Data gap | The item has no schedule link or need-by date, so nobody can tell if it's late. |
| SRH-2 | Critical | The need-by date has passed and it still isn't approved or answered. |
| SRH-3 | Critical | The latest safe date to submit (need-by minus lead time minus review) has passed. |
| SRH-4 | At risk | It's with the design team and the review allowance is used up. |
| SRH-5 | At risk | An RFI's response due date has passed. |
| SRH-6 | At risk / Watch | Needed soon (At risk within [NEAR_DAYS](@ajaxos/services/submittal_health.py:NEAR_DAYS), otherwise Watch). |

"Done" is read loosely from whatever the status says by [submittal_closed](@ajaxos/services/submittal_health.py:submittal_closed)
and [rfi_closed](@ajaxos/services/submittal_health.py:rfi_closed), because exports word statuses differently.
The health index is rule HI-1.

### Where the data comes from

By default the tool reads AjaxOS's own records (Procore's submittals and RFIs, P6's schedule) through
[rows_from_records](@ajaxos/services/submittal_health.py:rows_from_records). A team can instead
[import CSV exports](@ajaxos/static/js/views/submittal_health.js:importDialog) of their logs: the server reads them with
[parse_csv](@ajaxos/services/submittal_health.py:parse_csv), which matches column names loosely ("Ball In Court" =
ball_in_court) and refuses files with missing or repeated IDs. [import_csv](@ajaxos/api/health.py:import_csv) stores them
per project; [templates](@ajaxos/api/health.py:templates) hands out blank templates.

### Saved reviews

[save_snapshot](@ajaxos/api/health.py:save_snapshot) freezes today's report as a weekly check or the monthly review
(the [HealthSnapshot](@ajaxos/models.py:HealthSnapshot) table), so the trend line can compare weeks. The report itself is
built by [report](@ajaxos/api/health.py:report).
