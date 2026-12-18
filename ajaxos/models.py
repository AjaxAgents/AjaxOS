"""The AjaxOS data model: one tidy, shared shape for every piece of project information.

ELI5: Procore, P6 and CMiC each describe a project in their own language. Connectors
translate what they say into the classes below, so the rest of AjaxOS only ever has
to understand ONE language. Each class is a table in the database; each attribute is
a column. Every record remembers where it came from (`source`, `source_id`) and when
we last heard from that system (`synced_at`), so a report can always say
"this number came from CMiC at 6:02 this morning".

Money is stored in whole cents (integers) - never floating point - so totals always
add up to the penny. Durations are in working days (Mon-Fri).
"""
from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any, Optional

from sqlalchemy import JSON, Column, UniqueConstraint
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    """The current time in UTC (one helper so every timestamp is made the same way).

    Timestamps are "timezone-aware" (they carry their UTC label), which SQLModel requires;
    the browser converts them to each person's local time for display.
    """
    return datetime.now(UTC).replace(microsecond=0)


class SourceMixin(SQLModel):
    """Bookkeeping shared by every record that comes from an outside system."""

    source: str = Field(default="ajaxos", description="Which system this came from: procore, p6, outbuild, cmic or ajaxos")
    source_id: Optional[str] = Field(default=None, description="The record's ID inside that system")
    synced_at: Optional[datetime] = Field(default=None, description="When we last pulled it from that system")


# --------------------------------------------------------------------------- people & access


class User(SQLModel, table=True):
    """Someone who can sign in to AjaxOS. `role` decides which tools they can open."""

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    name: str
    title: str = ""
    role: str = Field(default="viewer", description="admin, executive, project_manager, superintendent, scheduler or viewer")
    password_hash: str  # the scrypt scramble (security.hash_password); empty = no password chosen yet, so nobody can sign in
    is_active: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    # Who may see CMiC data: "auto" = yes when the email is on a company domain (config.cmic_email_domains),
    # "always" / "never" = an admin's decision for this one person.
    cmic_access: str = "auto"
    # First sign-in (services/accounts.py). An admin adds a person with no password and is shown a one-time setup code;
    # the person uses it to choose their own password. Only a scrambled copy (sha256) of the code is kept.
    setup_code_hash: str = ""
    setup_expires_at: Optional[datetime] = None
    # When this person last chose a password themselves (empty = never).
    password_set_at: Optional[datetime] = None
    # The scramble of the server's own setup code (AJAXOS_SETUP_CODE) once this person has used it, so that same code
    # never works for them again. A new code on the server is how an operator rescues a locked-out admin.
    server_code_used: str = ""


class LoginSession(SQLModel, table=True):
    """A signed-in browser. The cookie holds `token`; deleting the row signs the browser out."""

    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime


class Preference(SQLModel, table=True):
    """A user's saved choices (dashboard layout, pinned tools, table columns, theme...).

    Stored as one JSON value per (user, key) so the frontend can save new kinds of
    preference without anyone having to change the database.
    """

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    key: str = Field(primary_key=True)
    value: Any = Field(default=None, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=utcnow)


class AuditEvent(SQLModel, table=True):
    """A permanent note of who changed what, and when. Nothing is edited silently."""

    id: Optional[int] = Field(default=None, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    project_id: Optional[int] = Field(default=None, foreign_key="project.id", index=True)
    action: str  # e.g. "daily_log.save", "delivery.create"
    target: str = ""  # e.g. "DailyLog 42"
    detail: Any = Field(default=None, sa_column=Column(JSON))


class Notification(SQLModel, table=True):
    """A message in someone's bell menu (e.g. 'RFI 031 is now in your court')."""

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    project_id: Optional[int] = Field(default=None, foreign_key="project.id")
    title: str
    body: str = ""
    link: str = ""  # a route inside the website, e.g. "#/p/1/rfis?open=12"
    kind: str = "info"  # info, warning, success
    read: bool = False
    created_at: datetime = Field(default_factory=utcnow)


# --------------------------------------------------------------------------- directory


class Company(SourceMixin, table=True):
    """A firm we work with: subcontractor, supplier, architect, owner..."""

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    kind: str = "subcontractor"  # subcontractor, supplier, architect, engineer, owner, ajax
    trade: str = ""
    phone: str = ""
    email: str = ""
    city: str = ""


class Contact(SourceMixin, table=True):
    """A person at one of those companies."""

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="company.id", index=True)
    name: str
    title: str = ""
    email: str = ""
    phone: str = ""


# --------------------------------------------------------------------------- projects


class Project(SourceMixin, table=True):
    """One job. Holds the IDs that link it to the same job inside Procore, P6 and CMiC."""

    id: Optional[int] = Field(default=None, primary_key=True)
    number: str = Field(index=True, unique=True)  # Ajax job number, e.g. "24-031"
    name: str
    client: str = ""
    sector: str = ""  # Healthcare, K-12, Data Center...
    address: str = ""
    city: str = ""
    state: str = ""
    timezone: str = "America/New_York"
    stage: str = "Construction"  # Preconstruction, Construction, Closeout, Warranty
    delivery_method: str = "CM at Risk"
    contract_value_cents: int = 0
    start_date: Optional[date] = None
    contract_completion: Optional[date] = None  # the finish date we owe the owner
    project_manager: str = ""
    superintendent: str = ""
    project_executive: str = ""
    scheduler: str = ""
    accent_hue: int = 215  # colour for the project's banner art (cosmetic only)
    # IDs of this same job in the other systems - how connectors find it.
    procore_project_id: Optional[str] = None
    p6_project_id: Optional[str] = None
    outbuild_project_id: Optional[str] = None
    cmic_job_code: Optional[str] = None


class ProjectMember(SQLModel, table=True):
    """Which users are on which project team (admins and executives see every project)."""

    project_id: int = Field(foreign_key="project.id", primary_key=True)
    user_id: int = Field(foreign_key="user.id", primary_key=True)


# --------------------------------------------------------------------------- schedule (P6 / Outbuild)


class Activity(SourceMixin, table=True):
    """One line of the schedule (a task or a milestone)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    code: str  # Activity ID as shown in P6, e.g. "A1240"
    name: str
    wbs: str = ""  # the group it belongs to, e.g. "Structure / Level 2"
    trade: str = ""
    responsible: str = ""
    duration_days: int = 0  # original duration (working days)
    remaining_days: int = 0
    pct_complete: float = 0.0  # 0-100
    is_milestone: bool = False
    # Planned dates frozen when the schedule was baselined.
    baseline_start: Optional[date] = None
    baseline_finish: Optional[date] = None
    # What actually happened (blank until it does).
    actual_start: Optional[date] = None
    actual_finish: Optional[date] = None
    # Current forecast, produced by the CPM engine (services/cpm.py).
    early_start: Optional[date] = None
    early_finish: Optional[date] = None
    late_start: Optional[date] = None
    late_finish: Optional[date] = None
    total_float: Optional[int] = None  # working days of slack; negative = behind the finish date
    is_critical: bool = False
    sort_order: int = 0


class ActivityLink(SQLModel, table=True):
    """'B can't start until A finishes' (plus a lag in working days). FS = finish-to-start."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    predecessor_id: int = Field(foreign_key="activity.id")
    successor_id: int = Field(foreign_key="activity.id")
    kind: str = "FS"
    lag_days: int = 0


# --------------------------------------------------------------------------- project management (Procore)


class Submittal(SourceMixin, table=True):
    """A package a subcontractor sends for the design team's approval before buying/installing."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    number: str  # e.g. "08 44 13-001"
    revision: int = 0
    spec_section: str = ""  # e.g. "08 44 13 - Glazed Curtain Walls"
    title: str
    kind: str = "Product Data"  # Product Data, Shop Drawings, Samples, Calculations...
    status: str = "Open"  # Draft, Open, Submitted, Revise & Resubmit, Approved, Approved as Noted, Rejected, Closed
    ball_in_court: str = ""
    responsible_company: str = ""
    submit_by: Optional[date] = None  # when the sub must hand it to us
    sent_to_design: Optional[date] = None
    due_from_design: Optional[date] = None
    returned: Optional[date] = None
    lead_time_days: int = 0  # calendar days to fabricate/ship after approval
    review_days: Optional[int] = None  # design review allowance in calendar days (blank = the project default, 14)
    prep_days: int = 0  # calendar days the sub needs to prepare the package
    required_on_site: Optional[date] = None
    activity_id: Optional[int] = Field(default=None, foreign_key="activity.id")  # the install activity it feeds
    description: str = ""


class RFI(SourceMixin, table=True):
    """A Request For Information: a question to the design team about the drawings/specs."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    number: int
    subject: str
    question: str = ""
    answer: str = ""
    status: str = "Open"  # Draft, Open, Closed
    ball_in_court: str = ""
    assignee: str = ""
    created_by: str = ""
    created: Optional[date] = None
    due: Optional[date] = None
    closed: Optional[date] = None
    spec_section: str = ""
    drawing_ref: str = ""
    location: str = ""
    cost_impact: str = "TBD"  # Yes, No, TBD
    cost_impact_cents: int = 0
    schedule_impact: str = "TBD"
    schedule_impact_days: int = 0
    need_by: Optional[date] = None  # when the field needs the answer (blank = the linked activity's start)
    activity_id: Optional[int] = Field(default=None, foreign_key="activity.id")


# --------------------------------------------------------------------------- field


class DailyLog(SourceMixin, table=True):
    """The superintendent's record of one day on site."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    log_date: date = Field(index=True)
    weather: Any = Field(default=None, sa_column=Column(JSON))  # {"am": "...", "pm": "...", "high": 78, "low": 61, "precip": 0.0}
    notes: str = ""
    safety_notes: str = ""
    delays: str = ""
    status: str = "Draft"  # Draft, Submitted
    created_by: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class ManpowerEntry(SQLModel, table=True):
    """One company's crew on one daily log (headcount x hours)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    log_id: int = Field(foreign_key="dailylog.id", index=True)
    company: str
    trade: str = ""
    workers: int = 0
    hours: float = 0.0
    location: str = ""
    notes: str = ""


class Delivery(SourceMixin, table=True):
    """A booked truck delivery (rules ported from the Granted gate-control app)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    company: str
    material: str
    gate: str = "Gate 1"
    zone: str = ""
    delivery_date: date = Field(index=True)
    slot_start: str = "07:00"  # HH:MM site time
    slot_end: str = "08:00"
    pallets: int = 0
    contact_name: str = ""
    contact_phone: str = ""
    activity_id: Optional[int] = Field(default=None, foreign_key="activity.id")
    status: str = "Approved"  # Approved, Needs review, Rejected, Cancelled, Arrived, No-show
    flags: Any = Field(default=None, sa_column=Column(JSON))  # rule codes and messages
    notes: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class AHJ(SQLModel, table=True):
    """An Authority Having Jurisdiction (the building department) and its inspection portal."""

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    jurisdiction: str = ""  # e.g. "City of Tampa, FL"
    portal_url: str = ""
    phone: str = ""
    notes: str = ""


class Inspection(SourceMixin, table=True):
    """A request for the AHJ (or a third party) to come inspect work."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    ahj_id: Optional[int] = Field(default=None, foreign_key="ahj.id")
    permit_number: str = ""
    inspection_type: str  # e.g. "Framing - Level 2"
    discipline: str = "Building"  # Building, Electrical, Plumbing, Mechanical, Fire, Site
    location: str = ""
    requested_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    time_window: str = "AM"
    status: str = "Draft"  # Draft, Requested, Scheduled, Passed, Partial, Failed, Cancelled
    inspector: str = ""
    result_notes: str = ""
    confirmation: str = ""
    activity_id: Optional[int] = Field(default=None, foreign_key="activity.id")


# --------------------------------------------------------------------------- financials (CMiC)


class BudgetLine(SourceMixin, table=True):
    """One cost code of the project budget (a row in the CMiC job cost report)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    cost_code: str  # e.g. "03-3000"
    description: str
    category: str = "Trades"  # GCs, GRs, Trades, Insurance, Fee, Contingency
    original_cents: int = 0
    approved_changes_cents: int = 0
    committed_cents: int = 0
    cost_to_date_cents: int = 0
    projected_cents: int = 0  # forecast final cost


class ChangeOrder(SourceMixin, table=True):
    """A change to the owner contract (adds/removes money and/or days)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    number: str
    title: str
    status: str = "Pending"  # Pending, Approved, Rejected, Void
    amount_cents: int = 0
    schedule_days: int = 0
    created: Optional[date] = None
    approved: Optional[date] = None
    reason: str = ""


class BillingPeriod(SourceMixin, table=True):
    """Month-end money position for one job (the same figures BGI's underbilling report reads)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    period_end: date = Field(index=True)
    contract_value_cents: int = 0
    cost_to_date_cents: int = 0
    billed_to_date_cents: int = 0
    ar_paid_cents: int = 0
    ar_outstanding_cents: int = 0
    ap_paid_voucher_cents: int = 0
    ap_paid_non_voucher_cents: int = 0
    ap_outstanding_cents: int = 0
    planned_cost_to_date_cents: int = 0  # the baseline cost curve, for the S-curve chart


# --------------------------------------------------------------------------- connector bookkeeping


class SyncRun(SQLModel, table=True):
    """One attempt by a connector to pull data in (shown on the Integrations page)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    connector: str = Field(index=True)  # procore, p6, outbuild, cmic
    project_id: Optional[int] = Field(default=None, foreign_key="project.id")
    started_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    ok: bool = False
    message: str = ""
    counts: Any = Field(default=None, sa_column=Column(JSON))  # {"submittals": 61, "rfis": 40}


# --------------------------------------------------------------------------- reports


class ReportSnapshot(SQLModel, table=True):
    """A frozen copy of a Project Status Report, so last month's report never changes."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    created_by: str = ""
    kind: str = "on_demand"  # on_demand, monthly
    title: str = ""
    payload: Any = Field(default=None, sa_column=Column(JSON))


# --------------------------------------------------------------------------- submittal & RFI health (services/submittal_health.py)


class HealthImport(SQLModel, table=True):
    """A project's own copy of one list for the health tool (schedule, submittal log or RFI log): a CSV export, rows
    pushed as JSON by another system, or rows typed in on the page.

    Kept apart from the live Procore/P6 records on purpose: a list can never overwrite what the connectors bring in.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    kind: str  # schedule, submittals, rfis
    filename: str = ""
    rows: Any = Field(default=None, sa_column=Column(JSON))  # list of {column: text}
    imported_at: datetime = Field(default_factory=utcnow)  # last change
    imported_by: str = ""
    via: str = "csv"  # how it last changed: csv (file import), api (JSON pushed by another system) or typed (on the page)


class HealthSnapshot(SQLModel, table=True):
    """A saved health review (weekly check or monthly IOR), so trends can be compared over time."""

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    review_date: date
    created_at: datetime = Field(default_factory=utcnow)
    created_by: str = ""
    data_source: str = "live"  # where each list came from (submittal_health.source_label); older reviews: ajaxos / import
    lookahead_days: int = 42
    review_days: int = 14
    health_index: Optional[int] = None
    critical: int = 0
    at_risk: int = 0
    watch: int = 0
    data_gaps: int = 0
    open_submittals: int = 0
    open_rfis: int = 0
    payload: Any = Field(default=None, sa_column=Column(JSON))  # the full report as it was that day


# --------------------------------------------------------------------------- monthly deliverables scorecard


class ScorecardItem(SQLModel, table=True):
    """One recurring monthly deliverable (e.g. "Updated master schedule", due the 5th), shared by every project."""

    id: Optional[int] = Field(default=None, primary_key=True)
    category: str  # Schedule, Financial, Project Health, Administrative Items
    title: str
    due_day: int = 10  # default day of the month it's due (clamped to the month's last day)
    source: str = ""  # where the requirement comes from, e.g. "IOR 3.4"
    evidence: str = ""  # an AjaxOS record that backs it up, if any: health_snapshot, status_report
    sort_order: int = 0
    is_active: bool = True


class ScorecardEntry(SQLModel, table=True):
    """One project's status for one deliverable in one month (at most one row per project, month and item)."""

    __table_args__ = (UniqueConstraint("project_id", "month", "item_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    month: str = Field(index=True)  # "2026-12"
    item_id: int = Field(foreign_key="scorecarditem.id", index=True)
    done: bool = False
    completed_at: Optional[datetime] = None
    completed_by: str = ""
    due: Optional[date] = None  # overrides the item's default due day for this project and month
    note: str = ""


# --------------------------------------------------------------------------- CMiC month-end export (services/cmic_snapshots.py)


class CmicExportLoad(SQLModel, table=True):
    """One load of CMiC's month-end UNDERBILLING_CASHPOSITION export (from a file or from BigQuery).

    Loading the same month again replaces that month's jobs; the earlier load stays listed here
    (active = False) so there is always a record of what was loaded, when and by whom.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    as_of: date = Field(index=True)  # the month-end the figures are for (the export's AP calculation date)
    source: str = "upload"  # upload, bigquery or demo
    filename: str = ""
    sheet: str = ""
    loaded_at: datetime = Field(default_factory=utcnow)
    loaded_by: str = ""
    jobs: int = 0
    problems: Any = Field(default=None, sa_column=Column(JSON))
    sha256: str = ""
    active: bool = True


class CmicJobRecord(SQLModel, table=True):
    """One job's row of a CMiC export, kept exactly as CMiC gave it (every rule re-runs on `record`)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    load_id: int = Field(foreign_key="cmicexportload.id", index=True)
    as_of: date = Field(index=True)
    job_code: str = Field(index=True)
    job_name: str = ""
    px: str = ""
    underbilled_cents: int = 0  # E1, stored for quick lists; the report recalculates it
    contract_cents: int = 0
    record: Any = Field(default=None, sa_column=Column(JSON))  # {COLUMN: value} as in the export


class IssuedSchedule(SQLModel, table=True):
    """The month-end Adjusted Underbillings schedule as the CFO issued it (BGI's schedule CSV), for the X checks."""

    id: Optional[int] = Field(default=None, primary_key=True)
    as_of: date = Field(index=True)  # its last period
    filename: str = ""
    loaded_at: datetime = Field(default_factory=utcnow)
    loaded_by: str = ""
    csv_text: str = ""
    active: bool = True


class CmicReport(SQLModel, table=True):
    """A report someone built on the My CMiC Jobs page: which jobs, which month-end, which sections.

    Only its owner sees it. The figures are rebuilt from the stored CMiC exports each time it is
    opened, so a report always shows what CMiC said for that month-end.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str
    as_of: date
    job_codes: Any = Field(default=None, sa_column=Column(JSON))  # ["24031", "25008", ...]
    sections: Any = Field(default=None, sa_column=Column(JSON))  # ["summary", "jobs", "ap", "subjobs", "trend"]
    created_at: datetime = Field(default_factory=utcnow)

