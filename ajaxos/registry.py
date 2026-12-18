"""The tool registry: the one list of every tool AjaxOS has (or will have), and who may use it.

ELI5: Think of this file as the building directory in a lobby. It lists every room
(tool), which floor it is on (category), whether it is open yet ("live") or still
behind hazard tape ("construction"), which outside system feeds it, and which
badge (role) opens its door. The website's menus are drawn from this list, and
the server checks this same list before answering any request - so the menu and
the locks can never disagree.

To open a new tool: build its page + API, then flip its `status` to "live" here.

Demo mode vs live mode: with made-up demo data every "live" tool works. With demo mode off ("live mode") a tool only
opens once the outside system it needs is connected; until then it shows the same hazard tape as an unbuilt tool,
saying what it's waiting for (tool_status / waiting_for). Nothing made-up is ever shown in live mode.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .config import settings
from .connectors import CONNECTORS

# Permission levels, weakest to strongest. "write" includes "read", "admin" includes both.
LEVELS = ("none", "read", "write", "admin")

ROLES: dict[str, dict[str, str]] = {
    "admin": {"label": "Administrator", "blurb": "Everything, everywhere, including integrations and users."},
    "executive": {"label": "Executive", "blurb": "Portfolio, financials and reports across every project."},
    "project_manager": {"label": "Project Manager", "blurb": "Submittals, RFIs, change orders and the project record."},
    "superintendent": {"label": "Superintendent", "blurb": "Daily logs, deliveries, inspections and the look-ahead."},
    "scheduler": {"label": "Scheduler", "blurb": "The CPM schedule, look-aheads and schedule health."},
    "viewer": {"label": "Viewer", "blurb": "Read-only access to project tools."},
}


@dataclass(frozen=True)
class Tool:
    """One tool on the menu: its id, name, group, icon, whether it's live or under construction, where its data comes
    from, which roles may read or change it, and any extra lock (like the CMiC company-email gate)."""
    id: str  # stable key used in URLs and permissions, e.g. "submittals"
    name: str  # what people see
    category: str  # the group it sits in on the Tools menu
    icon: str  # icon name (see static/js/ui/icons.js)
    scope: str = "project"  # "project" tools need a project; "company" tools span all projects
    status: str = "construction"  # "live" or "construction"
    source: str = "ajaxos"  # where its data comes from: procore, p6, outbuild, cmic, ajaxos
    blurb: str = ""  # one line for the Tools menu and the Under Construction popup
    # Permission per role. Roles not listed get the tool's `default` level.
    access: dict[str, str] = field(default_factory=dict)
    default: str = "read"
    # An extra lock on top of the role. "cmic" = CMiC data: also needs a company email (see gate_open).
    gate: str = ""
    # In live mode, the outside systems this tool needs before it has real data to show (any one will do). Left as
    # None it follows `source` (SOURCE_NEEDS); () means it needs none (it runs on AjaxOS's own records or lists).
    needs: tuple[str, ...] | None = None


# Shorthands so the table below stays readable.
ALL_READ = {}
PM_WRITE = {"project_manager": "write"}
FIELD_WRITE = {"superintendent": "write", "project_manager": "write"}
MONEY = {"executive": "read", "project_manager": "read", "superintendent": "none", "scheduler": "none", "viewer": "none"}

TOOLS: list[Tool] = [
    # ---- Company level -------------------------------------------------------------------
    Tool("portfolio", "Portfolio", "Company", "layout-grid", scope="company", status="live", source="ajaxos",
         blurb="Every project's health at a glance.", needs=("procore", "cmic")),  # projects arrive from Procore or CMiC
    Tool("company_reports", "Company Reports", "Company", "file-chart-column", scope="company", status="construction",
         blurb="Cross-project reporting and exports."),
    Tool("underbilling", "Underbilling", "Company", "scale", scope="company", status="live", source="cmic", gate="cmic",
         blurb="Month-end underbilling schedule from CMiC's export, every formula shown (BGI rules).",
         access={"executive": "write"}),
    Tool("cmic_data", "CMiC Data", "Company", "database", scope="company", status="live", source="cmic", gate="cmic",
         blurb="Every CMiC job's month-end figures, filtered and grouped any way you like."),
    Tool("cmic_mine", "My CMiC Jobs", "Company", "star", scope="company", status="live", source="cmic", gate="cmic",
         blurb="The CMiC jobs you follow, and reports on the jobs you pick.", default="write"),
    Tool("company_directory", "Company Directory", "Company", "contact", scope="company", status="live", source="procore",
         blurb="Every subcontractor, supplier and design firm."),
    Tool("ahj_directory", "AHJ Portals", "Company", "landmark", scope="company", status="live", source="ajaxos",
         blurb="Building departments and their inspection-scheduling portals."),
    Tool("integrations", "Integrations", "Admin", "plug", scope="company", status="live", source="ajaxos",
         blurb="Connections to Procore, P6, Outbuild and CMiC.", access={"admin": "admin"}, default="none"),
    Tool("users", "Users & Permissions", "Admin", "shield-check", scope="company", status="live", source="ajaxos",
         blurb="Who can see and change what.", access={"admin": "admin"}, default="none"),
    Tool("cheatsheet", "CheatSheet", "Help", "book-marked", scope="company", status="live", source="ajaxos",
         blurb="Every part of AjaxOS explained in plain words, with the code it describes open beside it."),

    # ---- Project: core --------------------------------------------------------------------
    Tool("home", "Project Home", "Core Tools", "house", status="live", blurb="Your customizable project dashboard."),
    Tool("directory", "Directory", "Core Tools", "users", status="live", source="procore", blurb="The project team and companies."),
    Tool("documents", "Documents", "Core Tools", "folder-open", source="procore", blurb="Project files and folders."),
    Tool("drawings", "Drawings", "Core Tools", "layers", source="procore", blurb="Current drawing set with revisions and markups."),
    Tool("specifications", "Specifications", "Core Tools", "book-open", source="procore", blurb="The project manual by section."),
    Tool("photos", "Photos", "Core Tools", "camera", source="procore", blurb="Site photos by date and location."),
    Tool("tasks", "Tasks", "Core Tools", "list-checks", blurb="Personal and team to-dos."),
    Tool("emails", "Emails", "Core Tools", "mail", source="procore", blurb="Project correspondence log."),

    # ---- Project: project management -----------------------------------------------------
    Tool("submittals", "Submittals", "Project Management", "file-check", status="live", source="procore",
         blurb="Submittal register tied to the install dates in the schedule.", access=PM_WRITE),
    Tool("rfis", "RFIs", "Project Management", "message-circle-question", status="live", source="procore",
         blurb="Questions to the design team, with cost and schedule impact.", access=FIELD_WRITE),
    Tool("meetings", "Meetings", "Project Management", "calendar-clock", source="procore", blurb="Agendas, minutes and action items."),
    Tool("punch_list", "Punch List", "Project Management", "list-todo", source="procore", blurb="Deficiencies to close before turnover."),
    Tool("observations", "Observations", "Project Management", "eye", source="procore", blurb="Quality and safety observations."),
    Tool("transmittals", "Transmittals", "Project Management", "send", source="procore", blurb="Formal document transmittals."),
    Tool("submittal_health", "Submittal & RFI Health", "Project Management", "heart-pulse", status="live", source="procore",
         blurb="Which open submittals and RFIs threaten the work they feed, sorted by urgency.",
         access={"project_manager": "write", "executive": "write"},
         needs=()),  # works before Procore/P6 are connected, on the project's own lists (CSV, API or typed in; SRH-7)
    Tool("submittal_review", "Submittal Pre-Review", "Project Management", "scan-search", source="ajaxos",
         blurb="Ajax Submittal Manager: first-pass spec compliance review with Bluebeam markups.", access=PM_WRITE),

    # ---- Project: field ------------------------------------------------------------------
    Tool("daily_log", "Daily Log", "Field", "notebook-pen", status="live", source="procore",
         blurb="Weather, manpower, notes, deliveries and inspections for each day.", access=FIELD_WRITE),
    Tool("deliveries", "Deliveries", "Field", "truck", status="live", source="ajaxos",
         blurb="Gate and laydown booking with the Granted delivery rules.", access=FIELD_WRITE),
    Tool("inspections", "Inspections", "Field", "clipboard-check", status="live", source="ajaxos",
         blurb="AHJ inspection requests and results, with portal links.", access=FIELD_WRITE),
    Tool("safety", "Safety & Incidents", "Field", "hard-hat", source="procore", blurb="Incidents, near misses and toolbox talks."),
    Tool("timesheets", "Timesheets", "Field", "timer", source="procore", blurb="Crew hours by cost code."),
    Tool("equipment", "Equipment", "Field", "forklift", source="procore", blurb="Equipment on site and its hours."),

    # ---- Project: scheduling ---------------------------------------------------------------
    Tool("schedule", "Schedule", "Scheduling", "chart-gantt", status="live", source="p6",
         blurb="Fast Gantt view of the P6 / Outbuild schedule with CPM float.", access={"scheduler": "write"}),
    Tool("lookahead", "Look-Ahead", "Scheduling", "calendar-range", status="live", source="p6",
         blurb="3- and 6-week look-aheads built from the live schedule.", access={"scheduler": "write", "superintendent": "write"}),
    Tool("schedule_health", "Schedule Health", "Scheduling", "activity", source="p6",
         blurb="DCMA 14-point checks on every schedule update."),

    # ---- Project: financials ---------------------------------------------------------------
    Tool("budget", "Budget", "Financials", "wallet", status="live", source="cmic",
         blurb="Cost codes: budget, committed, cost to date and forecast.", access=MONEY, default="read"),
    Tool("change_orders", "Change Orders", "Financials", "file-diff", status="live", source="cmic",
         blurb="Owner change orders with money and days.",
         access={**MONEY, "project_manager": "write"}),
    Tool("billing", "Billing & Cash", "Financials", "landmark", status="live", source="cmic",
         blurb="Billed vs. earned, underbilling and cash position by month.", access=MONEY),
    Tool("commitments", "Commitments", "Financials", "handshake", source="cmic", blurb="Subcontracts and purchase orders.", access=MONEY),
    Tool("invoicing", "Invoicing", "Financials", "receipt", source="cmic", blurb="Pay applications in and out.", access=MONEY),

    # ---- Project: reporting ----------------------------------------------------------------
    Tool("status_report", "Status Report", "Reporting", "file-text", status="live", source="ajaxos",
         blurb="One validated report from every system: on demand or monthly.",
         access={"executive": "write", "project_manager": "write"},
         needs=("procore", "p6", "outbuild", "cmic")),  # it cross-checks those systems; with none connected it has nothing to check
    Tool("scorecard", "Monthly Scorecard", "Reporting", "clipboard-list", status="live", source="ajaxos",
         blurb="Monthly deliverables checklist (IOR) per project, with history and a regional view.",
         access={"executive": "write", "project_manager": "write", "scheduler": "write"}),
]

TOOLS_BY_ID: dict[str, Tool] = {t.id: t for t in TOOLS}

# Which connector(s) feed a tool, by its `source`, when the tool doesn't list its own `needs`. P6 and Outbuild both
# supply schedules, so either will do.
SOURCE_NEEDS: dict[str, tuple[str, ...]] = {
    "procore": ("procore",), "p6": ("p6", "outbuild"), "outbuild": ("outbuild", "p6"), "cmic": ("cmic",), "ajaxos": (),
}


def needs_of(tool: Tool) -> tuple[str, ...]:
    """The connectors this tool needs for real data (any one of them): its own `needs`, or what its source implies."""
    return tool.needs if tool.needs is not None else SOURCE_NEEDS.get(tool.source, ())


def waiting_for(tool: Tool) -> list[str]:
    """In live mode, the names of the systems this tool is still waiting for (["Procore"]); empty when it can run."""
    if settings.demo_mode:
        return []
    needs = needs_of(tool)
    if not needs or any(CONNECTORS[k].is_configured() for k in needs if k in CONNECTORS):
        return []
    return [CONNECTORS[k].label for k in needs if k in CONNECTORS]


def tool_status(tool: Tool) -> str:
    """Whether a tool opens right now: "live", or "construction" when it isn't built yet OR (live mode) the system it
    needs isn't connected. The menus and the server guard (security.require) both use this, so they always agree."""
    if tool.status != "live":
        return tool.status
    return "construction" if waiting_for(tool) else "live"


# The order categories appear in on the Tools menu.
CATEGORY_ORDER = ["Core Tools", "Project Management", "Field", "Scheduling", "Financials", "Reporting", "Company", "Admin", "Help"]


def permission(role: str, tool_id: str) -> str:
    """How much a role may do in a tool: "none", "read", "write" or "admin".

    Admins can do everything. Everyone else gets what the tool's `access` table says,
    or the tool's `default` if their role is not mentioned.
    """
    if role == "admin":
        return "admin"
    tool = TOOLS_BY_ID.get(tool_id)
    if tool is None:
        return "none"
    return tool.access.get(role, tool.default)


def allows(role: str, tool_id: str, needed: str = "read") -> bool:
    """True when `role` has at least `needed` level in `tool_id` (the role alone; see user_allows)."""
    return LEVELS.index(permission(role, tool_id)) >= LEVELS.index(needed)


def email_domain(email: str) -> str:
    """The part after the LAST @, lower-cased ("pat@ajaxbuildingcompany.com" -> "ajaxbuildingcompany.com").

    Empty when it isn't an address at all (no @, or nothing before it), so it can never match a domain.
    """
    local, at, domain = (email or "").strip().lower().rpartition("@")
    return domain if at and local else ""


def gate_open(user, gate: str) -> bool:
    """Does this person pass a tool's extra lock?

    "cmic": an admin's per-person choice wins ("always" / "never"); otherwise ("auto") the email's
    domain must be exactly one of config.cmic_email_domains. Exact match on purpose, so
    "x@ajaxbuildingcompany.com.evil.net" or "ajaxbuildingcompany.com@evil.net" never get in.
    """
    if not gate:
        return True
    if gate == "cmic":
        choice = getattr(user, "cmic_access", "auto") or "auto"
        if choice in ("always", "never"):
            return choice == "always"
        return email_domain(user.email) in settings.cmic_email_domains
    return False  # an unknown gate stays shut


def user_permission(user, tool_id: str) -> str:
    """What this person may do in a tool: their role's level, or "none" if the tool's gate is shut."""
    tool = TOOLS_BY_ID.get(tool_id)
    level = permission(user.role, tool_id)
    if tool is not None and level != "none" and not gate_open(user, tool.gate):
        return "none"
    return level


def user_allows(user, tool_id: str, needed: str = "read") -> bool:
    """True when this person (role AND gate) has at least `needed` level in `tool_id`."""
    return LEVELS.index(user_permission(user, tool_id)) >= LEVELS.index(needed)


def tools_for(user) -> list[dict]:
    """Every tool, each tagged with what this person may do in it (the frontend greys out 'none').

    `gate_blocked` is true when the role would allow the tool but its extra lock is shut, so the page can say why
    ("company email") instead of blaming the role. `status` is the tool's status right now (tool_status) and
    `waiting_for` names the systems it still needs in live mode.
    """
    out = []
    for t in TOOLS:
        d = asdict(t)
        d.pop("access")
        d.pop("default")
        d.pop("needs")
        d["status"] = tool_status(t)  # "construction" in live mode until its system is connected
        d["waiting_for"] = waiting_for(t)  # e.g. ["Procore"], for the hazard-tape note
        d["permission"] = user_permission(user, t.id)
        d["gate_blocked"] = bool(t.gate) and d["permission"] == "none" and allows(user.role, t.id, "read")
        out.append(d)
    return out


def permission_matrix() -> dict:
    """Role x tool grid for the Users & Permissions page."""
    return {
        "roles": [{"id": r, **meta} for r, meta in ROLES.items()],
        "tools": [{"id": t.id, "name": t.name, "category": t.category, "status": tool_status(t), "gate": t.gate} for t in TOOLS],
        "grid": {r: {t.id: permission(r, t.id) for t in TOOLS} for r in ROLES},
    }
