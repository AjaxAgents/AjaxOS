<!-- summary: submittal and RFI registers, tied to the schedule so you know when each one is needed -->
<!-- tools: submittals, rfis -->
## Submittals and RFIs

### Submittals

A **submittal** is the paperwork (product data, shop drawings, samples) a subcontractor sends to the architect for
approval before buying or building something. Procore tracks *where* each one is. AjaxOS also knows *when* it's
needed, because each submittal points at the schedule activity it feeds (the [Submittal](@ajaxos/models.py:Submittal)
table has an `activity_id`).

[The Submittals page](@ajaxos/static/js/views/submittals.js:render) is the register: filter, group by spec section or
status, and open any item in a [drawer](@ajaxos/static/js/views/submittals.js:render.openItem). The drawer shows a
[procurement timeline](@ajaxos/static/js/views/submittals.js:timeline): submit, design review, fabrication and
delivery, lined up against the install date.

Behind it, [submittal_out](@ajaxos/api/pm.py:submittal_out) adds what AjaxOS works out for each submittal:

- **Procurement risk** from [procurement_risk](@ajaxos/services/status_report.py:procurement_risk): counting back from
  the install date by the lead time and the review time, will the material arrive in time?
- **Overdue to submit:** still with the subcontractor after its "submit by" date.
- **Late from design:** with the architect past the date it was due back.

New submittals get the next number in their spec section ([create_submittal](@ajaxos/api/pm.py:create_submittal)).
Edits copy only the allowed fields and are audited ([update_submittal](@ajaxos/api/pm.py:update_submittal)).

### RFIs

An **RFI** (Request For Information) is a written question to the design team when the drawings don't answer
something, like "which detail applies at grid C?". [The RFIs page](@ajaxos/static/js/views/rfis.js:render) lists every
RFI with who has it (the "ball in court"), how long it's been open, and what it might cost in money or days. Open one
in its [drawer](@ajaxos/static/js/views/rfis.js:render.openItem) to answer or close it.

[rfi_out](@ajaxos/api/pm.py:rfi_out) adds days open, whether it's overdue, and the activity it affects (and whether
that activity is critical). Asking an RFI ([create_rfi](@ajaxos/api/pm.py:create_rfi)) gives it the next number,
today's date and your name; closing it ([update_rfi](@ajaxos/api/pm.py:update_rfi)) fills in the closed date.

Superintendents can ask and answer RFIs as well as project managers: the registry gives both roles write access
(`FIELD_WRITE` in [the registry](@ajaxos/registry.py:FIELD_WRITE)).
