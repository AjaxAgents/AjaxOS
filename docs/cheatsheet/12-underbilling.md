<!-- summary: the month-end Adjusted Underbillings schedule, built from CMiC's export with the BGI rules -->
<!-- tools: underbilling -->
## Underbilling

A job is **underbilled** when it has cost more than we've billed the owner. Ajax is carrying that difference on its own
money, so finance watches it closely. Every month CMiC produces one export, `UNDERBILLING_CASHPOSITION_RPT`, with a row
per job: what the job has cost, what we've billed, what the owner has paid, what we've paid out, and a breakdown by
sub-job. This tool turns that export into the CFO's **Adjusted Underbillings schedule**.

The engine is a rule-for-rule port of BGI's JavaScript engine, with the same rule IDs, so both tools always agree.
It lives in [underbilling_report.py](@ajaxos/services/underbilling_report.py).

### Loading a month-end

Finance loads the export as a file ([loadDialog](@ajaxos/static/js/views/underbilling.js:loadDialog)) or straight from
BigQuery ([refresh_from_bigquery](@ajaxos/api/underbilling.py:refresh_from_bigquery)). Either way:

1. The file is read: Excel with AjaxOS's own [read_workbook](@ajaxos/services/xlsx.py:read_workbook) (no extra library
   needed), or CSV. [records_from_file](@ajaxos/services/cmic_snapshots.py:records_from_file) picks the right sheet.
2. Every job is parsed by [parse_records](@ajaxos/services/underbilling_report.py:parse_records) into a
   [Job](@ajaxos/services/underbilling_report.py:Job), money turned into cents with [cents](@ajaxos/services/underbilling_report.py:cents).
   Rounding copies JavaScript exactly ([_int](@ajaxos/services/underbilling_report.py:_int)) so AjaxOS and BGI never differ by a cent.
3. Each job's sub-jobs are read from the `SUBJOB_DETAIL` column by [parse_subjobs](@ajaxos/services/underbilling_report.py:parse_subjobs).
4. [store_export](@ajaxos/services/cmic_snapshots.py:store_export) keeps it as that month's figures: one
   [CmicExportLoad](@ajaxos/models.py:CmicExportLoad) and one [CmicJobRecord](@ajaxos/models.py:CmicJobRecord) per job, kept
   *exactly* as CMiC gave it so every rule can be re-run later. Loading a month again replaces it.

### Don't trust the file: re-do every formula

[export_checks](@ajaxos/services/underbilling_report.py:export_checks) re-works every figure instead of trusting CMiC's own
totals, allowing 2 cents for rounding:

- **E1** underbilled = cost to date − billed to date (positive means underbilled). **E2** overbilled is the mirror.
- **E3** cash position = AR paid − AP paid (what the owner paid us minus what we paid out).
- **E4** AP paid = voucher payments + non-voucher payments. **E5** net billed = collected + still owed.
- **E6** the job's row equals the sum of its sub-jobs. **E7** cash position % = cash ÷ contract.
- **P1** cost to date can't be less than AP already paid. **P2** billed can't be more than 105% of the contract.

A job that fails a check is flagged, and the page says which and why. Click any job and its drawer
([showCmicJob](@ajaxos/static/js/views/cmic_job.js:showCmicJob)) shows [every formula worked out](@ajaxos/services/underbilling_report.py:worked)
with the real numbers, plus its AP split by category and its sub-jobs.

### Building the schedule

[schedule_from_exports](@ajaxos/services/underbilling_report.py:schedule_from_exports) and
[build_report](@ajaxos/services/underbilling_report.py:build_report) apply the schedule rules:

- **S1** a job is listed when it's underbilled. **S2** jobs under $10,000 roll into one "small jobs" line.
- **S3** subtotals and the total add up. **S4** jobs are split into "in process" and "not started" (start date after the report date).
- **S5** the change since last month, using last month's stored export, with new and cleared lines marked.
- **S6** each job's share of the total and its rank.

AP is sorted into categories (GCs, GRs, Trades, Insurance...) by the end of each sub-job's name, by
[categorize](@ajaxos/services/underbilling_report.py:categorize); [ap_by_category](@ajaxos/services/underbilling_report.py:ap_by_category)
adds them up.

### Checking an issued schedule

If the CFO has already issued a schedule, load it with [issuedDialog](@ajaxos/static/js/views/underbilling.js:issuedDialog).
[parse_schedule](@ajaxos/services/underbilling_report.py:parse_schedule) reads it and two more rules compare it with CMiC:
**X0** every job on the schedule is in the export, and **X1** the amounts agree within $1 (the schedule is printed in whole dollars).

### Downloading

[workbook](@ajaxos/services/cmic_snapshots.py:workbook) builds the Excel download (Schedule, Jobs, AP by category, Data check, About)
with AjaxOS's own [write_workbook](@ajaxos/services/xlsx.py:write_workbook). The page itself is
[underbilling.js](@ajaxos/static/js/views/underbilling.js:render); its data comes from [schedule](@ajaxos/api/underbilling.py:schedule).
Like every CMiC tool, it's behind the [company-email lock](#the-cmic-company-email-lock).
