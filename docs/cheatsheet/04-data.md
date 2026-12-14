<!-- summary: the tables everything is stored in, and the rules that keep them tidy -->
## Where everything is stored

All of AjaxOS's information lives in tables described in [models.py](@ajaxos/models.py). Each table is a Python
class; each field is a column. Every connector writes into these same tables, and every page reads from them. That
shared shape is what lets AjaxOS compare Procore with P6 with CMiC.

### The tables, by area

- **People and access:** [User](@ajaxos/models.py:User), [LoginSession](@ajaxos/models.py:LoginSession),
  [Preference](@ajaxos/models.py:Preference) (your saved layouts and choices), [AuditEvent](@ajaxos/models.py:AuditEvent),
  [Notification](@ajaxos/models.py:Notification).
- **Companies and jobs:** [Company](@ajaxos/models.py:Company), [Contact](@ajaxos/models.py:Contact),
  [Project](@ajaxos/models.py:Project) (which also holds the job's ID in Procore, P6 and CMiC),
  [ProjectMember](@ajaxos/models.py:ProjectMember).
- **Schedule:** [Activity](@ajaxos/models.py:Activity) and [ActivityLink](@ajaxos/models.py:ActivityLink) ("B can't
  start until A finishes").
- **Project management:** [Submittal](@ajaxos/models.py:Submittal), [RFI](@ajaxos/models.py:RFI).
- **Field:** [DailyLog](@ajaxos/models.py:DailyLog), [ManpowerEntry](@ajaxos/models.py:ManpowerEntry),
  [Delivery](@ajaxos/models.py:Delivery), [AHJ](@ajaxos/models.py:AHJ), [Inspection](@ajaxos/models.py:Inspection).
- **Money:** [BudgetLine](@ajaxos/models.py:BudgetLine), [ChangeOrder](@ajaxos/models.py:ChangeOrder),
  [BillingPeriod](@ajaxos/models.py:BillingPeriod).
- **CMiC month-ends:** [CmicExportLoad](@ajaxos/models.py:CmicExportLoad), [CmicJobRecord](@ajaxos/models.py:CmicJobRecord),
  [IssuedSchedule](@ajaxos/models.py:IssuedSchedule), [CmicReport](@ajaxos/models.py:CmicReport).
- **Reports and reviews:** [ReportSnapshot](@ajaxos/models.py:ReportSnapshot), [HealthImport](@ajaxos/models.py:HealthImport),
  [HealthSnapshot](@ajaxos/models.py:HealthSnapshot), [ScorecardItem](@ajaxos/models.py:ScorecardItem),
  [ScorecardEntry](@ajaxos/models.py:ScorecardEntry).
- **Connector runs:** [SyncRun](@ajaxos/models.py:SyncRun).

### Three tidy habits

1. **Money is whole cents.** A field like `contract_value_cents` holds 123456 for $1,234.56. Adding up thousands of
   cents never loses a penny, unlike decimals. The website turns cents back into dollars only when showing them,
   with [money](@ajaxos/static/js/core/dom.js:money).
2. **Durations are working days.** The schedule counts Monday to Friday. [to_index](@ajaxos/services/cpm.py:to_index)
   numbers working days so the maths is simple subtraction.
3. **Every synced record remembers where it came from.** [SourceMixin](@ajaxos/models.py:SourceMixin) gives records a
   `source` (procore, p6, cmic, ajaxos), the `source_id` in that system, and `synced_at`. A connector updates the
   record with the same `(source, source_id)` instead of making a duplicate.

### Adding a field safely

The database can only grow. To add a field, give it a default in models.py. On start-up,
[add_missing_columns](@ajaxos/db.py:add_missing_columns) notices the new column and adds it to existing databases,
including the one saved inside people's browsers by [the preview](#the-browser-preview). Columns are never renamed
or dropped, because that would break older databases and lose data.
