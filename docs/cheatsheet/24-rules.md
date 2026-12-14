<!-- summary: every business rule ID in one table, with where it lives -->
## Every business rule by ID

Every rule AjaxOS applies has an ID and a test. If a number looks wrong, find its rule here and click through to the code.

| IDs | What they cover | Where |
| --- | --- | --- |
| E1-E7 | Underbilling formulas, re-worked from CMiC's own figures | [export_checks](@ajaxos/services/underbilling_report.py:export_checks), [evaluate_job](@ajaxos/services/underbilling.py:evaluate_job) |
| P1-P2 | Can the figure even be right? (cost vs AP paid, billed vs contract) | [export_checks](@ajaxos/services/underbilling_report.py:export_checks) |
| S1-S6 | Building the month-end underbilling schedule | [schedule_from_exports](@ajaxos/services/underbilling_report.py:schedule_from_exports), [build_report](@ajaxos/services/underbilling_report.py:build_report) |
| X0-X1 | An issued schedule against CMiC | [build_report](@ajaxos/services/underbilling_report.py:build_report) |
| R01-R10 | Delivery booking (Granted) | [evaluate](@ajaxos/services/deliveries.py:evaluate) |
| SRH-1 to SRH-6, HI-1 | Submittal & RFI health | [analyze](@ajaxos/services/submittal_health.py:analyze) |
| SC-1 to SC-3 | Monthly scorecard due dates, status, score | [due_date](@ajaxos/services/scorecard.py:due_date), [status](@ajaxos/services/scorecard.py:status), [stats](@ajaxos/services/scorecard.py:stats) |
| SCH, SUB, FIN, X-1, FLD | The status report's fact-check | [run_checks](@ajaxos/services/status_report.py:run_checks) |
| BQ-1 to BQ-5 | BigQuery read-only locks | [check](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.check) |
| CPM | Critical path: forward and backward pass, float | [compute](@ajaxos/services/cpm.py:compute) |

The BGI rules (E, P, S, X) mirror BGI's own rules document word for word, and the delivery rules mirror Granted's business
rules, so the tools always agree.
