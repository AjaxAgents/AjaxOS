<!-- summary: one report built from every system, fact-checked, on demand or monthly -->
<!-- tools: status_report -->
## Status Report

The Project Status Report is one report built from every system: the schedule from P6, submittals, RFIs and logs from
Procore, money from CMiC. Then it fact-checks itself: do the systems agree with each other?

### Building it

Open [the page](@ajaxos/static/js/views/status_report.js:render) and the report is built right then by
[build_report](@ajaxos/services/status_report.py:build_report), which gathers five summaries:

- [Schedule](@ajaxos/services/status_report.py:schedule_summary): % complete, forecast finish against the contract date,
  the critical path, float, and what's late.
- [Submittals](@ajaxos/services/status_report.py:submittal_summary): counts by status, overdue, late from design, average
  review time, and the ones that threaten critical work.
- [RFIs](@ajaxos/services/status_report.py:rfi_summary): open and overdue counts, average days to answer, cost and
  schedule impacts.
- [Field](@ajaxos/services/status_report.py:field_summary): manpower over the last 30 days, logs filed, deliveries and inspections.
- [Money](@ajaxos/services/status_report.py:financial_summary): budget, change orders, billing and cash, with the same
  underbilling formulas as the company tool.

### The fact-check

[run_checks](@ajaxos/services/status_report.py:run_checks) compares the systems. Each check has an ID, says what it tests,
passes or fails with the evidence, and names the systems it compared:

| Check | Tests |
| --- | --- |
| SCH-1 | The schedule logic has no loops. |
| SCH-2 | Every activity is tied in (no open ends). |
| SCH-3 | Progress follows the logic (no out-of-sequence work). |
| SCH-4 | The forecast meets the contract completion date. |
| SUB-1 | Every submittal feeds a schedule activity. |
| SUB-2 | No submittal threatens an install date. |
| FIN-1 | The budget matches the contract including approved changes. |
| FIN-2 | Cost to date never goes backwards. |
| FIN-3 | Billing passes BGI's plausibility rules (P1, P2). |
| X-1 | Money spent tracks work in place (CMiC against P6). |
| FLD-1 | A daily log was submitted every working day. |

The cover page shows a plain traffic light from [health](@ajaxos/services/status_report.py:health), and
[sources_status](@ajaxos/services/status_report.py:sources_status) says when each system last synced.

### Snapshots

"Save snapshot" (or the monthly report) freezes a copy with [take_snapshot](@ajaxos/api/reports.py:take_snapshot), as a
[ReportSnapshot](@ajaxos/models.py:ReportSnapshot), so last month's report never changes after the fact. Everyone reads
the live report and snapshots through [redact](@ajaxos/api/reports.py:redact), which removes the money for roles that can't
open Budget.

To add a check: add it to `run_checks()` with an ID and the systems it compares, and add a test.
