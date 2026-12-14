"""Monthly deliverables scorecard: did each project turn in its monthly reports on time?

ELI5: every month each project owes the region a set of deliverables - the schedule update, the
cost review, the RFI and submittal health report, the client report and so on. This file holds
that checklist (taken from the Ajax regional scorecard prototype, based on the IOR checklist),
works out each item's due date for a given month, and counts what's complete and what's
overdue. The suggested due days are editable defaults, not approved company deadlines.

Rules:
  SC-1  Due date = the item's due day in that month, or the month's last day if the month is
        shorter (31 -> Feb 28). A project can override the date for one month.
  SC-2  Status: Complete when checked; Overdue when not checked and the due date is before
        today; otherwise Pending. Overdue is judged as of today, also for past months.
  SC-3  Completion rate = complete / items, rounded to a whole percent.
Completion means the team verified the deliverable exists, not that the project is healthy.
"""
from __future__ import annotations

import calendar
import re
from datetime import date

from sqlmodel import Session, select

from ..models import HealthSnapshot, ReportSnapshot, ScorecardItem

CATEGORIES = ["Schedule", "Financial", "Project Health", "Administrative Items"]
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

# (category, deliverable, default due day, where it comes from, AjaxOS evidence)
DEFAULT_ITEMS = [
    ("Schedule", "Updated master schedule / monthly update", 5, "IOR 3.4", ""),
    ("Schedule", "Schedule health / critical path review", 7, "IOR 3.1-3.2", ""),
    ("Schedule", "4-week lookahead and constraint review", 5, "IOR 3.3", ""),
    ("Schedule", "Schedule narrative and recovery actions", 8, "IOR 3.5", ""),
    ("Schedule", "Procurement / buyout milestone review", 10, "IOR 2.1", ""),
    ("Financial", "Monthly job cost / cost-to-complete review", 10, "IOR 6.1", ""),
    ("Financial", "P&L / forecast and executive summary", 12, "IOR 0.1, 6.2", ""),
    ("Financial", "Pay application and billing status", 15, "Monthly report", ""),
    ("Financial", "AR / AP and cash flow review", 15, "Monthly report", ""),
    ("Financial", "Change management / contingency log", 12, "Monthly report", ""),
    ("Project Health", "RFI and submittal health report", 8, "IOR 5.2", "health_snapshot"),
    ("Project Health", "Risk register / constraints log", 8, "IOR 5.4", ""),
    ("Project Health", "Safety inspections / AHA review", 8, "IOR 7.1-7.3", ""),
    ("Project Health", "Quality / punchlist / deficiency review", 8, "IOR 4.3", ""),
    ("Project Health", "Material tracking and long-lead items", 10, "IOR 5.3", ""),
    ("Project Health", "Site logistics / permits / MOP review", 10, "IOR 4.1, 4.4", ""),
    ("Administrative Items", "Project meeting minutes / action log", 5, "IOR 5.1", ""),
    ("Administrative Items", "Monthly executive / client report", 15, "Monthly report", "status_report"),
    ("Administrative Items", "Project progress photos and staffing review", 10, "Monthly report", ""),
    ("Administrative Items", "Contract deliverables / closeout status", 15, "IOR 1.1-1.2", ""),
]


def ensure_items(db: Session) -> None:
    """Load the default checklist the first time the scorecard is used."""
    if db.exec(select(ScorecardItem)).first() is None:
        for n, (cat, title, day, src, ev) in enumerate(DEFAULT_ITEMS):
            db.add(ScorecardItem(category=cat, title=title, due_day=day, source=src, evidence=ev, sort_order=n))
        db.commit()


def month_bounds(month: str) -> tuple[date, date]:
    """The first and last day of a month like '2026-12'."""
    y, m = (int(x) for x in month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def due_date(month: str, day: int) -> date:
    """SC-1."""
    first, last = month_bounds(month)
    return first.replace(day=min(max(1, int(day or 1)), last.day))


def status(done: bool, due: date, today: date) -> str:
    """SC-2."""
    if done:
        return "Complete"
    return "Overdue" if due < today else "Pending"


def stats(rows: list[dict]) -> dict:
    """SC-3, for any list of item rows (one category, one project, ...)."""
    total = len(rows)
    done = sum(1 for r in rows if r["done"])
    return {"total": total, "done": done, "overdue": sum(1 for r in rows if r["status"] == "Overdue"),
            "outstanding": total - done, "rate": round(100 * done / total) if total else 0}


def evidence(db: Session, project_id: int, month: str) -> dict[str, str]:
    """What AjaxOS itself saw that month, to back up an item (shown as a hint, never auto-checked)."""
    first, last = month_bounds(month)
    out = {}
    h = db.exec(select(HealthSnapshot).where(HealthSnapshot.project_id == project_id, HealthSnapshot.review_date >= first,
                                             HealthSnapshot.review_date <= last).order_by(HealthSnapshot.review_date.desc())).first()
    if h:
        out["health_snapshot"] = f"Health review saved for {h.review_date:%b} {h.review_date.day} (index {h.health_index if h.health_index is not None else 'n/a'})"
    reports = [r for r in db.exec(select(ReportSnapshot).where(ReportSnapshot.project_id == project_id)).all()
               if r.created_at and first <= r.created_at.date() <= last]
    if reports:
        r = max(reports, key=lambda x: x.created_at)
        out["status_report"] = f"Status report saved {r.created_at:%b} {r.created_at.day}" + (" (monthly)" if r.kind == "monthly" else "")
    return out
