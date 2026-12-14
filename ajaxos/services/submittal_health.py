"""Submittal & RFI health: which open submittals and RFIs threaten the work they feed.

ELI5: every submittal and RFI is waiting on someone, and most of them hold up a piece of work
in the schedule. This file lines each one up against the date that work needs it ("need by"),
works out the latest safe day to act, and sorts everything into Critical, At risk, Watch or
Data gap. Rebuilt from the Ajax "Submittal & RFI Health Monitor" prototype (same rules, now
with IDs and tests). Dates are counted in calendar days, like supplier lead times.

The rules, in the order they are tried (the first one that matches decides):
  SRH-1 Data gap  - open item with no schedule link or no need-by date (never assumed fine).
  SRH-2 Critical  - the need-by date has passed and it is still open.
  SRH-3 Critical  - submittal not sent yet, and its latest safe submission date has passed:
                    latest = need-by - (lead time + review allowance + prep time).
  SRH-4 At risk   - submittal sent for review, not back, and the review allowance has run out.
  SRH-5 At risk   - RFI past its response due date.
  SRH-6 At risk / Watch - still open and needed within the look-ahead window:
                    At risk if needed within 14 days, otherwise Watch.
  HI-1  Health index = 100 - 100 x (critical + 0.5 x at risk + 0.25 x data gaps) / open items,
        never below 0; blank when there are no submittals or RFIs. An early-warning signal,
        not a CPM analysis or a contract-compliance rating.

Closed means: submittals marked approved / approved as noted / no exceptions / closed
(but not "not approved"); RFIs marked closed / answered / resolved. Everything else is open.

Two places the records can come from, both turned into the same plain rows first:
- AjaxOS records (Procore submittals and RFIs, P6 activities): `rows_from_records`.
- CSV exports imported into the tool (for testing a job's own logs): `rows_from_imports`.
"""
from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta
from typing import Any, Iterable

SEVERITIES = ("Critical", "At risk", "Watch", "Data gap")
NEAR_DAYS = 14  # "At risk" rather than "Watch" when needed within this many days

# The columns of each CSV, as in the prototype's templates. Order = template order.
FIELDS: dict[str, list[str]] = {
    "schedule": ["activity_id", "activity_name", "start", "finish", "critical"],
    "submittals": ["id", "title", "spec_section", "activity_id", "status", "required_on_site", "lead_days", "review_days",
                   "prep_days", "planned_submit", "actual_submit", "returned_date", "responsible", "ball_in_court", "revision"],
    "rfis": ["id", "subject", "activity_id", "status", "submitted_date", "due_date", "answered_date", "responsible",
             "ball_in_court", "impact", "need_by"],
}
ID_FIELD = {"schedule": "activity_id", "submittals": "id", "rfis": "id"}
MAX_IMPORT_ROWS = 20_000


# --------------------------------------------------------------------------- small helpers


def as_date(value: Any) -> date | None:
    """A date from a date, a datetime or 'YYYY-MM-DD' text (anything else counts as missing)."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip()[:10]) if value not in (None, "") else None
    except ValueError:
        return None


def as_days(value: Any, default: int = 0) -> int:
    """A whole number of days; blank means `default`, negatives count as 0."""
    if value in (None, ""):
        return default
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return default


def submittal_closed(status: Any) -> bool:
    """Does this submittal status mean it's done (approved, no exceptions, closed)? 'Not approved' doesn't count."""
    s = str(status or "").lower()
    if "not approved" in s or "unapproved" in s:
        return False
    return "approved" in s or "no exceptions" in s or "closed" in s


def rfi_closed(status: Any) -> bool:
    """Does this RFI status mean it's done (closed, answered, resolved)?"""
    s = str(status or "").lower()
    return any(w in s for w in ("closed", "answered", "resolved"))


def is_critical(value: Any) -> bool:
    """Read 'is this activity critical?' from whatever a spreadsheet says (yes, true, 1, critical, y)."""
    return str(value or "").strip().lower() in ("yes", "true", "1", "critical", "y")


# --------------------------------------------------------------------------- the rules


def analyze(schedule: Iterable[dict], submittals: Iterable[dict], rfis: Iterable[dict], asof: date,
            lookahead: int = 42, review_days: int = 14) -> dict:
    """Run SRH-1..6 and HI-1 over plain rows (see FIELDS). Returns the report the tool shows."""
    acts = {str(a.get("activity_id") or "").strip(): a for a in schedule if str(a.get("activity_id") or "").strip()}
    submittals, rfis = list(submittals), list(rfis)
    issues: list[dict] = []
    open_s = open_r = linked = 0

    def flag(rule: str, severity: str, kind: str, r: dict, act: dict | None, need: date | None, reason: str, **extra) -> None:
        """Record one problem item: which rule, how bad, what it is, the work it threatens, when that work needs it and
        how many days are left."""
        issues.append({
            "rule": rule, "severity": severity, "type": kind, "id": str(r.get("id") or ""), "ref": r.get("ref"),
            "title": r.get("title") or r.get("subject") or "",
            "activity": (act or {}).get("activity_name") or r.get("activity_id") or "",
            "activity_id": r.get("activity_id") or "", "activity_critical": is_critical((act or {}).get("critical")),
            "need_by": need.isoformat() if need else None, "days_to_need": (need - asof).days if need else None,
            "owner": r.get("responsible") or "", "ball_in_court": r.get("ball_in_court") or "", "reason": reason, **extra,
        })

    for r in submittals:
        act = acts.get(str(r.get("activity_id") or "").strip())
        linked += act is not None
        if submittal_closed(r.get("status")):
            continue
        open_s += 1
        need = as_date(r.get("required_on_site")) or as_date((act or {}).get("start"))
        review = as_days(r.get("review_days"), review_days)
        latest = need - timedelta(days=as_days(r.get("lead_days")) + review + as_days(r.get("prep_days"))) if need else None
        sent, back, planned = as_date(r.get("actual_submit")), as_date(r.get("returned_date")), as_date(r.get("planned_submit"))
        extra = {"latest_submit": latest.isoformat() if latest else None, "planned_submit": planned.isoformat() if planned else None}
        if act is None or need is None:
            flag("SRH-1", "Data gap", "Submittal", r, act, need, "No schedule link or need-by date", **extra)
        elif asof > need:
            flag("SRH-2", "Critical", "Submittal", r, act, need, "Need-by date passed without approval", **extra)
        elif sent is None and asof > latest:
            flag("SRH-3", "Critical", "Submittal", r, act, need, f"Latest safe submission date passed ({latest.isoformat()})", **extra)
        elif sent is not None and back is None and asof > sent + timedelta(days=review):
            flag("SRH-4", "At risk", "Submittal", r, act, need, f"Review allowance used up (due back {(sent + timedelta(days=review)).isoformat()})", **extra)
        elif (need - asof).days <= lookahead:
            note = f"Open, needed within the look-ahead; latest safe submit {latest.isoformat()}" + (f", planned {planned.isoformat()}" if planned else "")
            flag("SRH-6", "At risk" if (need - asof).days <= NEAR_DAYS else "Watch", "Submittal", r, act, need, note, **extra)

    for r in rfis:
        act = acts.get(str(r.get("activity_id") or "").strip())
        linked += act is not None
        if rfi_closed(r.get("status")):
            continue
        open_r += 1
        need = as_date(r.get("need_by")) or as_date((act or {}).get("start"))
        due = as_date(r.get("due_date"))
        if act is None or need is None:
            flag("SRH-1", "Data gap", "RFI", r, act, need, "No schedule link or need-by date")
        elif asof > need:
            flag("SRH-2", "Critical", "RFI", r, act, need, "Need-by date passed without an answer")
        elif due is not None and asof > due:
            flag("SRH-5", "At risk", "RFI", r, act, need, f"Response due date passed ({due.isoformat()})")
        elif (need - asof).days <= lookahead:
            note = "Open, needed within the look-ahead" + ("" if as_date(r.get("submitted_date")) else "; submitted date missing")
            flag("SRH-6", "At risk" if (need - asof).days <= NEAR_DAYS else "Watch", "RFI", r, act, need, note)

    order = {s: i for i, s in enumerate(SEVERITIES)}
    issues.sort(key=lambda x: (order[x["severity"]], x["days_to_need"] if x["days_to_need"] is not None else 10**6))
    counts = {s: sum(1 for x in issues if x["severity"] == s) for s in SEVERITIES}
    total = len(submittals) + len(rfis)
    index = None
    if total:  # HI-1
        weight = counts["Critical"] + 0.5 * counts["At risk"] + 0.25 * counts["Data gap"]
        index = max(0, round(100 - 100 * weight / max(1, open_s + open_r)))
    return {
        "asof": asof.isoformat(), "lookahead_days": lookahead, "review_days": review_days,
        "health_index": index, "counts": counts, "issues": issues,
        "open_submittals": open_s, "total_submittals": len(submittals), "open_rfis": open_r, "total_rfis": len(rfis),
        "quality": {"activities": len(acts), "linked": linked, "total": total,
                    "linked_pct": round(100 * linked / total) if total else None,
                    "critical_activities": sum(1 for a in acts.values() if is_critical(a.get("critical")))},
    }


# --------------------------------------------------------------------------- where rows come from


def rows_from_records(activities, submittals, rfis) -> tuple[list[dict], list[dict], list[dict]]:
    """AjaxOS records (Procore + P6) -> the plain rows `analyze` reads."""
    code = {a.id: a.code for a in activities}
    schedule = [{"activity_id": a.code, "activity_name": a.name, "start": a.actual_start or a.early_start or a.baseline_start,
                 "finish": a.actual_finish or a.early_finish or a.baseline_finish, "critical": "yes" if a.is_critical else ""}
                for a in activities]
    subs = [{"ref": s.id, "id": s.number + (f" R{s.revision}" if s.revision else ""), "title": s.title, "spec_section": s.spec_section,
             "activity_id": code.get(s.activity_id, ""), "status": s.status, "required_on_site": s.required_on_site,
             "lead_days": s.lead_time_days, "review_days": s.review_days, "prep_days": s.prep_days,
             "planned_submit": s.submit_by, "actual_submit": s.sent_to_design, "returned_date": s.returned,
             "responsible": s.responsible_company, "ball_in_court": s.ball_in_court, "revision": s.revision} for s in submittals]
    rf = [{"ref": r.id, "id": f"RFI {r.number:03d}", "subject": r.subject, "activity_id": code.get(r.activity_id, ""), "status": r.status,
           "submitted_date": r.created, "due_date": r.due, "answered_date": r.closed, "responsible": r.assignee,
           "ball_in_court": r.ball_in_court, "impact": r.schedule_impact, "need_by": r.need_by} for r in rfis]
    return schedule, subs, rf


def rows_from_imports(imports: dict[str, list[dict]], activities=None) -> tuple[list[dict], list[dict], list[dict]]:
    """Imported CSV rows -> the plain rows `analyze` reads. Without an imported schedule, the
    submittals and RFIs link to the project's live (P6) schedule by activity ID instead."""
    schedule = imports.get("schedule")
    if not schedule and activities is not None:
        schedule = rows_from_records(activities, [], [])[0]
    return list(schedule or []), list(imports.get("submittals") or []), list(imports.get("rfis") or [])


# --------------------------------------------------------------------------- CSV import


def parse_csv(text: str, kind: str) -> list[dict]:
    """Read one exported log. Headers are matched loosely ('Ball In Court' = ball_in_court);
    the ID column is required and IDs must be unique. Raises ValueError with a plain message."""
    if kind not in FIELDS:
        raise ValueError(f"Unknown list '{kind}'.")
    reader = csv.reader(io.StringIO(text.lstrip("﻿")))
    rows = [r for r in reader if any(c.strip() for c in r)]
    if not rows:
        raise ValueError("The file is empty.")
    headers = [h.strip().lower().replace(" ", "_").replace("-", "_") for h in rows[0]]
    id_col = ID_FIELD[kind]
    if id_col not in headers:
        raise ValueError(f"Missing the '{id_col}' column. Download the template to see the expected columns.")
    if len(rows) - 1 > MAX_IMPORT_ROWS:
        raise ValueError(f"More than {MAX_IMPORT_ROWS:,} rows; split the file.")
    out, seen = [], set()
    for raw in rows[1:]:
        rec = {f: (raw[headers.index(f)].strip() if f in headers and headers.index(f) < len(raw) else "") for f in FIELDS[kind]}
        if not rec[id_col]:
            continue
        if rec[id_col] in seen:
            raise ValueError(f"'{rec[id_col]}' appears twice in the {id_col} column.")
        seen.add(rec[id_col])
        out.append(rec)
    if not out:
        raise ValueError(f"No rows with a {id_col}.")
    return out
