<!-- summary: every CMiC job with a dropdown for every way to slice it, and your own job list and reports -->
<!-- tools: cmic_data, cmic_mine -->
## CMiC Data and My CMiC Jobs

Both pages read the stored CMiC month-end exports (the same ones [Underbilling](#underbilling) uses), and both sit
behind the [company-email lock](#the-cmic-company-email-lock): you must be signed in with an Ajax company email, or have
an admin's say-so. Their routes are in [api/cmic.py](@ajaxos/api/cmic.py).

### CMiC Data: every job, sliced any way you like

[The CMiC Data page](@ajaxos/static/js/views/cmic_data.js:render) puts every job from a month-end export in one table and
gives you a dropdown for each way finance and operations usually slice it:

- **Month-end**, and the job's **business unit**, **project executive**, **region**, **area manager**,
  **status** (started or not), **billing position** and **AR status**.
- **Underbilled** band and **contract size** band, worked out by [bands](@ajaxos/services/cmic_snapshots.py:bands).
- **Data checks:** every row, only rows failing a check, only clean rows, or one specific rule.
- **Following:** only the jobs you follow, or the ones you don't. **In AjaxOS:** jobs that have an AjaxOS project.
- **Group by**, **Columns** (Billing, Cash & AR & AP, AP by category, or Everything) and **Sort**.

The dropdowns are listed once in [FILTERS](@ajaxos/static/js/views/cmic_data.js:FILTERS); [shown](@ajaxos/static/js/views/cmic_data.js:render.shown)
applies them and [apply](@ajaxos/static/js/views/cmic_data.js:render.apply) redraws the totals strip (jobs, contract,
underbilled, overbilled, cash, AP outstanding) for exactly the rows you're looking at. Your filters are remembered.
Star a job to follow it, export what's shown as CSV, or click a job for its drawer with every formula worked out.

Each row is built on the server by [job_rows](@ajaxos/services/cmic_snapshots.py:job_rows): every CMiC figure plus what
AjaxOS works out (change since last month, AP by category, failed checks). [jobs](@ajaxos/api/cmic.py:jobs) adds the
dropdown choices and marks which jobs you follow and which have an AjaxOS project you can open.

### My CMiC Jobs: just the jobs you care about

[The My CMiC Jobs page](@ajaxos/static/js/views/cmic_mine.js:render) opens on only the jobs you picked (say jobs 7, 34 and
102). Add a job by typing its number or name, remove one with its x, or star jobs on the CMiC Data page. Each job is a
card with how underbilled it is, how that changed since last month (with a small trend line), its cash position and any
failed checks.

- Your list is saved just for you by [save_mine](@ajaxos/api/cmic.py:save_mine), as a preference. Every code is checked
  first by [_clean_codes](@ajaxos/api/cmic.py:_clean_codes): it must look like a CMiC job code, repeats are dropped, and
  there's a limit of 200.
- [mine](@ajaxos/api/cmic.py:mine) returns your jobs with their month-by-month history, any you follow that aren't in this
  month's export, and your saved reports.

### Reports on the jobs you pick

**New report** opens the [report builder](@ajaxos/static/js/views/cmic_mine.js:render.builder). It **starts from your last
report**: the same jobs and the same sections. From there you can add any job, remove jobs, switch to the jobs you
follow, or start empty. Pick the month-end and sections (summary table, every formula per job, AP by category, sub-jobs,
underbilled by month) and build it.

- [create_report](@ajaxos/api/cmic.py:create_report) saves the report's *choices* (a [CmicReport](@ajaxos/models.py:CmicReport)):
  title, month-end, jobs and sections. That saved choice is what the next report starts from.
- The figures are never stored in the report. [report_data](@ajaxos/api/cmic.py:report_data) rebuilds them from the stored
  CMiC export every time you [open the report](@ajaxos/static/js/views/cmic_mine.js:render.openReport), so a report can never
  disagree with CMiC.
- Reports are private: [_own_report](@ajaxos/api/cmic.py:_own_report) treats anyone else's report as if it didn't exist.
- Print a report, or download it as Excel with [report_workbook](@ajaxos/api/cmic.py:report_workbook) (sheets for jobs, AP by
  category, sub-jobs and underbilled by month).
- The copy button on a saved report starts a new report from that one instead of the last.
