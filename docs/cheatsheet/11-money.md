<!-- summary: budget by cost code, owner change orders, and billing & cash by month -->
<!-- tools: budget, change_orders, billing -->
## Budget, Change Orders and Billing

These three project tools show money from CMiC. Only roles with Budget access can open them (`MONEY` in
[the registry](@ajaxos/registry.py:MONEY)), and their figures are [hidden from everyone else](#money-is-hidden-from-roles-without-budget).
All three pages are in [financials.js](@ajaxos/static/js/views/financials.js).

### Budget

[The Budget page](@ajaxos/static/js/views/financials.js:renderBudget) has one row per cost code: what we planned to
spend, what's committed in subcontracts, what's been spent, and what we now expect to spend in total. Red means the
forecast is over budget. [budget](@ajaxos/api/financials.py:budget) works out the extra columns from the
[BudgetLine](@ajaxos/models.py:BudgetLine) figures:

- **Revised budget** = original + approved changes.
- **Variance** = revised − projected (negative means over budget).
- **Uncommitted** = revised − committed.
- **% spent** = cost to date ÷ projected.

### Change Orders

[The Change Orders page](@ajaxos/static/js/views/financials.js:renderChangeOrders) lists changes to the owner's contract
(money and days), from [change_orders](@ajaxos/api/financials.py:change_orders). The status report checks the budget still matches the contract plus approved changes (rule FIN-1).

### Billing & Cash

[The Billing & Cash page](@ajaxos/static/js/views/financials.js:renderBilling) shows each month-end: billed against earned,
underbilling, and cash position (what the owner has paid us minus what we've paid out). The figures are
[BillingPeriod](@ajaxos/models.py:BillingPeriod) rows, filled from CMiC's month-end export by
[feed_billing](@ajaxos/services/cmic_snapshots.py:feed_billing).

Every figure is worked out with the same BGI formulas the company [Underbilling](#underbilling) tool uses, by
[evaluate_job](@ajaxos/services/underbilling.py:evaluate_job). Click any month and
[showFormulas](@ajaxos/static/js/views/financials.js:showFormulas) shows each one with the real numbers filled in, from
[Figure](@ajaxos/services/underbilling.py:Figure) objects: the rule ID, the formula in words, and the worked sum.
