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

The tool reads three lists: the **schedule**, the **submittal log** and the **RFI log**. Each list has two possible
sources, and the **Data** panel on the page shows which one each list is using
([drawSources](@ajaxos/static/js/views/submittal_health.js:render.drawSources)):

- **Live:** AjaxOS's own records, filled by the connectors: Procore's submittals and RFIs, P6's (or Outbuild's)
  schedule. [rows_from_records](@ajaxos/services/submittal_health.py:rows_from_records) turns them into plain rows.
- **List:** the project's own copy of that list, kept in AjaxOS ([HealthImport](@ajaxos/models.py:HealthImport)). It can
  be filled three ways, and all three end up the same:
  - **a CSV export** uploaded on the page ([import_csv](@ajaxos/api/health.py:import_csv), read by
    [parse_csv](@ajaxos/services/submittal_health.py:parse_csv), with [templates](@ajaxos/api/health.py:templates) to
    download);
  - **rows sent by another system** as JSON ([put_list](@ajaxos/api/health.py:put_list)): the door for integrations
    and scripts that already have the data, so nobody has to upload files by hand;
  - **rows typed in** or deleted one at a time in the list editor
    ([listDrawer](@ajaxos/static/js/views/submittal_health.js:listDrawer), [add_row](@ajaxos/api/health.py:add_row),
    [delete_row](@ajaxos/api/health.py:delete_row)).

  Every route checks rows the same way with [clean_rows](@ajaxos/services/submittal_health.py:clean_rows): only the
  template's columns, column names matched loosely ("Ball In Court" = ball_in_court), an ID in every row and no ID
  twice. Bad data gets a plain "no" saying what to fix; it's never half-stored. Lists never change the Procore or P6
  records.

**Rule SRH-7** decides the default for each list: **live** when its system is connected (or demo data stands in for
it), otherwise **list** ([default_sources](@ajaxos/services/submittal_health.py:default_sources), using
[live_available](@ajaxos/api/health.py:live_available)). A person can switch any list either way, and the choice is
remembered for that project ([resolve_sources](@ajaxos/api/health.py:resolve_sources)). This is how the tool is ready
for the APIs: a job can start today with CSV exports, and as each system is connected its list moves over to live
data on its own, one system at a time, while the rest keep using their lists.

On a live site with nothing connected yet, there are no projects either; an admin can add one by hand
([add_project](@ajaxos/api/projects.py:add_project), from the "No projects yet" page or the project switcher) and use
this tool on it straight away.

### Saved reviews

[save_snapshot](@ajaxos/api/health.py:save_snapshot) freezes today's report as a weekly check or the monthly review
(the [HealthSnapshot](@ajaxos/models.py:HealthSnapshot) table), so the trend line can compare weeks. Each review
remembers where its lists came from ([source_label](@ajaxos/services/submittal_health.py:source_label)); saving again
for the same date and the same sources replaces that day's review rather than adding a second one. The report itself is
built by [report](@ajaxos/api/health.py:report).
