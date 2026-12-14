"""CMiC Data and My CMiC Jobs: every CMiC job's month-end figures, your own job list, and your reports.

ELI5: CMiC (through its month-end export or BigQuery) tells AjaxOS about every job in the
company at once - it doesn't know or care who is asking. So AjaxOS decides who may look:
these routes only open for people with a company email (the "cmic" gate in registry.py;
an admin can set one person to Always or Never on the Users page).

- CMiC Data: one row per job with every figure, plus the choices for each filter dropdown.
- My CMiC Jobs: the jobs you picked to follow (saved for you), and reports on any jobs you
  choose. A report remembers its jobs and sections, and the next report starts from the last one.
"""
from __future__ import annotations

import base64
import re
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import CmicReport, Preference, Project, User
from ..security import require, visible_project_ids
from ..services import cmic_snapshots as cs
from ..services import underbilling_report as ub
from .common import audit

router = APIRouter(prefix="/api/cmic", tags=["cmic"])
MY_JOBS_KEY = "cmic:my-jobs"
SECTIONS = ["summary", "jobs", "ap", "subjobs", "trend"]
JOB_CODE = re.compile(r"^[A-Za-z0-9._\-/ ]{1,40}$")
FACETS = ["bu", "px", "region", "area_manager", "ar_status", "position", "status", "under_band", "size_band"]


def _month(db: Session, as_of: Optional[date]) -> date | None:
    """Which month-end to show: the one asked for (if it's loaded) or else the newest. None when no CMiC export is loaded
    yet."""
    months = cs.months(db)
    if not months:
        return None
    if as_of is None:
        return months[-1]
    if as_of not in months:
        raise HTTPException(404, f"No CMiC export is loaded for {as_of.isoformat()}.")
    return as_of


def _links(db: Session, user: User) -> dict[str, int]:
    """CMiC job code -> AjaxOS project id, for projects this person can open."""
    ids = visible_project_ids(db, user)
    return {p.cmic_job_code: p.id for p in db.exec(select(Project).where(col(Project.id).in_(ids))).all() if p.cmic_job_code}


def _my_jobs(db: Session, user: User) -> list[str]:
    """The job codes this person follows, from their saved preference (ignores anything that isn't text)."""
    pref = db.get(Preference, (user.id, MY_JOBS_KEY))
    return [c for c in (pref.value if pref and isinstance(pref.value, list) else []) if isinstance(c, str)]


def _clean_codes(codes: list[str]) -> list[str]:
    """Tidy a list of job codes typed or picked by a person: trim, refuse anything that doesn't look like a CMiC job
    code, drop repeats, and cap at 200."""
    out = []
    for c in codes:
        c = str(c).strip()
        if not JOB_CODE.match(c):
            raise HTTPException(422, f"'{c[:40]}' is not a CMiC job code.")
        if c not in out:
            out.append(c)
    if len(out) > 200:
        raise HTTPException(422, "Pick 200 jobs or fewer.")
    return out


# --------------------------------------------------------------------------- CMiC Data


@router.get("/jobs")
def jobs(as_of: Optional[date] = None, user: User = Depends(require("cmic_data")), db: Session = Depends(get_session)) -> dict:
    """Every job in the month's CMiC export, and the values each filter can take."""
    month = _month(db, as_of)
    if month is None:
        return {"months": [], "as_of": None, "jobs": [], "facets": {}, "source": None}
    rows = cs.job_rows(db, month)
    links = _links(db, user)
    mine = set(_my_jobs(db, user))
    for r in rows:
        r["project_id"] = links.get(r["code"])
        r["mine"] = r["code"] in mine
    facets = {f: sorted({r[f] for r in rows if r[f]}) for f in FACETS}
    facets["failed"] = [k for k in ub.CHECK_TEXT if any(k in r["failed"] for r in rows)]
    earlier = [m for m in cs.months(db) if m < month]
    return {"months": cs.months(db), "as_of": month, "prior_as_of": earlier[-1] if earlier else None, "jobs": rows,
            "facets": facets, "source": cs.load_info(cs.active_load(db, month)),
            "checks": {k: v[0] for k, v in ub.CHECK_TEXT.items()}}


@router.get("/jobs/{code}")
def job(code: str, as_of: Optional[date] = None, user: User = Depends(require("cmic_data")), db: Session = Depends(get_session)) -> dict:
    """One CMiC job for one month-end: every figure, each formula worked out, AP by category, sub-jobs and its month-by-
    month history."""
    month = _month(db, as_of)
    d = cs.job_detail(db, code, month) if month else None
    if d is None:
        raise HTTPException(404, "That job isn't in this month's CMiC export.")
    return d | {"project_id": _links(db, user).get(code)}


# --------------------------------------------------------------------------- My CMiC Jobs


def _history(db: Session, codes: list[str]) -> dict[str, list[dict]]:
    """Underbilling by month for each job (only the active load of each month counts)."""
    from ..models import CmicExportLoad, CmicJobRecord  # noqa: PLC0415

    active = {x.id for x in db.exec(select(CmicExportLoad).where(CmicExportLoad.active == True)).all()}  # noqa: E712
    out: dict[str, list[dict]] = {c: [] for c in codes}
    if not codes:
        return out
    for r in db.exec(select(CmicJobRecord).where(col(CmicJobRecord.job_code).in_(codes)).order_by(CmicJobRecord.as_of)).all():
        if r.load_id in active:
            out[r.job_code].append({"as_of": r.as_of, "under": r.underbilled_cents})
    return out


def _report_out(r: CmicReport) -> dict:
    """A saved report's label: its title, month-end, jobs and sections (not the figures - those are rebuilt when it's
    opened)."""
    return {"id": r.id, "title": r.title, "as_of": r.as_of, "job_codes": r.job_codes or [], "sections": r.sections or [],
            "created_at": r.created_at}


@router.get("/mine")
def mine(user: User = Depends(require("cmic_mine")), db: Session = Depends(get_session)) -> dict:
    """Your followed jobs (latest month, with their history), the job list to pick from, and your reports."""
    month = _month(db, None)
    codes = _my_jobs(db, user)
    rows = cs.job_rows(db, month) if month else []
    by_code = {r["code"]: r for r in rows}
    links = _links(db, user)
    history = _history(db, codes)
    selected = [by_code[c] | {"history": history[c], "project_id": links.get(c)} for c in codes if c in by_code]
    reports = db.exec(select(CmicReport).where(CmicReport.user_id == user.id)
                      .order_by(col(CmicReport.created_at).desc(), col(CmicReport.id).desc()).limit(30)).all()
    return {"months": cs.months(db), "as_of": month, "selection": codes, "jobs": selected,
            "missing": [c for c in codes if c not in by_code],
            "all_jobs": [{"code": r["code"], "name": r["name"], "px": r["px"]} for r in sorted(rows, key=lambda r: r["code"])],
            "reports": [_report_out(r) for r in reports], "last_report": _report_out(reports[0]) if reports else None,
            "sections": SECTIONS}


class Selection(BaseModel):
    """The jobs a person follows, as a list of CMiC job codes."""
    codes: list[str] = Field(default_factory=list)


@router.put("/mine")
def save_mine(body: Selection, user: User = Depends(require("cmic_mine", "write")), db: Session = Depends(get_session)) -> dict:
    """Save which jobs you follow (just for you)."""
    codes = _clean_codes(body.codes)
    pref = db.get(Preference, (user.id, MY_JOBS_KEY)) or Preference(user_id=user.id, key=MY_JOBS_KEY)
    pref.value = codes
    db.add(pref)
    db.commit()
    return {"selection": codes}


class ReportBody(BaseModel):
    """What 'Build report' sends: a title, the month-end, the jobs to include and which sections to show."""
    title: str = Field(min_length=1, max_length=120)
    as_of: Optional[date] = None
    job_codes: list[str] = Field(min_length=1)
    sections: list[str] = Field(default_factory=lambda: list(SECTIONS))


def _own_report(db: Session, user: User, rid: int) -> CmicReport:
    """Fetch a saved report only if it belongs to this person; anyone else's report acts as if it doesn't exist."""
    r = db.get(CmicReport, rid)
    if r is None or r.user_id != user.id:  # someone else's report: as if it didn't exist
        raise HTTPException(404, "Report not found.")
    return r


@router.post("/reports")
def create_report(body: ReportBody, user: User = Depends(require("cmic_mine", "write")), db: Session = Depends(get_session)) -> dict:
    """Save a new report (title, month-end, jobs, sections) for this person. It becomes their 'last report', so the next
    one starts from the same jobs."""
    month = _month(db, body.as_of)
    if month is None:
        raise HTTPException(422, "No CMiC export is loaded yet.")
    sections = [s for s in SECTIONS if s in body.sections] or ["summary"]
    r = CmicReport(user_id=user.id, title=body.title.strip(), as_of=month, job_codes=_clean_codes(body.job_codes), sections=sections)
    db.add(r)
    db.flush()
    audit(db, user, "cmic.report", r.title, None, {"as_of": month.isoformat(), "jobs": len(r.job_codes)})
    db.commit()
    db.refresh(r)
    return _report_out(r)


@router.get("/reports")
def list_reports(user: User = Depends(require("cmic_mine")), db: Session = Depends(get_session)) -> list[dict]:
    """This person's saved reports, newest first."""
    rows = db.exec(select(CmicReport).where(CmicReport.user_id == user.id).order_by(col(CmicReport.created_at).desc(), col(CmicReport.id).desc())).all()
    return [_report_out(r) for r in rows]


def report_data(db: Session, r: CmicReport) -> dict:
    """The report's figures, rebuilt from the stored CMiC export for its month-end."""
    rows = {x["code"]: x for x in cs.job_rows(db, r.as_of)}
    codes = r.job_codes or []
    jobs = [rows[c] for c in codes if c in rows]
    totals = {k: sum(j[k] for j in jobs) for k in ("contract", "cost", "billed", "under", "ar_paid", "ar_out", "ap_paid", "ap_out", "cash")}
    detail = {c: cs.job_detail(db, c, r.as_of) for c in codes if c in rows} if {"jobs", "ap", "subjobs"} & set(r.sections or []) else {}
    return {"jobs": jobs, "missing": [c for c in codes if c not in rows], "totals": totals, "detail": detail,
            "history": _history(db, codes) if "trend" in (r.sections or []) else {}}


@router.get("/reports/{rid}")
def get_report(rid: int, user: User = Depends(require("cmic_mine")), db: Session = Depends(get_session)) -> dict:
    """Open one of your saved reports, with its figures rebuilt from the stored CMiC export for its month-end."""
    r = _own_report(db, user, rid)
    return _report_out(r) | {"data": report_data(db, r)}


@router.delete("/reports/{rid}")
def delete_report(rid: int, user: User = Depends(require("cmic_mine", "write")), db: Session = Depends(get_session)) -> dict:
    """Delete one of your saved reports (the CMiC data itself is untouched)."""
    r = _own_report(db, user, rid)
    db.delete(r)
    audit(db, user, "cmic.report.delete", r.title)
    db.commit()
    return {"ok": True}


@router.get("/reports/{rid}/workbook")
def report_workbook(rid: int, user: User = Depends(require("cmic_mine")), db: Session = Depends(get_session)) -> dict:
    """The report as an Excel file (base64 inside JSON so it also works in the browser preview)."""
    from ..services.xlsx import write_workbook  # noqa: PLC0415

    r = _own_report(db, user, rid)
    d = report_data(db, r)
    jobs = [["Job", "Name", "Project executive", "Status", "Contract", "Cost to date", "Billed to date", "Underbilled (E1)",
             "Change since last month", "AR paid", "AR outstanding", "AP paid", "AP outstanding", "Cash position (E3)",
             "Cash position %", "Billed %", "Checks not met"]]
    for j in d["jobs"]:
        jobs.append([j["code"], j["name"], j["px"], j["status"], *(j[k] / 100 for k in ("contract", "cost", "billed", "under")),
                     j["under_change"] / 100 if j["under_change"] is not None else None,
                     *(j[k] / 100 for k in ("ar_paid", "ar_out", "ap_paid", "ap_out", "cash")), j["cash_pct"], j["pct_billed"], ", ".join(j["failed"])])
    t = d["totals"]
    jobs.append(["", "Total", "", "", t["contract"] / 100, t["cost"] / 100, t["billed"] / 100, t["under"] / 100, None, t["ar_paid"] / 100,
                 t["ar_out"] / 100, t["ap_paid"] / 100, t["ap_out"] / 100, t["cash"] / 100, None, None, ""])
    sheets = [{"name": "Jobs", "rows": jobs, "bold_rows": {len(jobs) - 1},
               "formats": ["text", "text", "text", "text", *["cents"] * 10, "pct", "pct", "text"], "widths": [10, 34, 20, 12, *[15] * 10, 11, 9, 16]}]
    if d["detail"]:
        ap = [["Job", "Category", "AP paid", "AP outstanding", "Open invoices"]]
        subs = [["Job", "Sub-job", "Name", "Category", "Cost", "Billed", "AP paid", "AP outstanding"]]
        for code, det in d["detail"].items():
            for row in det["ap"]["rows"]:
                ap.append([code, row["label"], row["ap_paid"] / 100, row["ap_out"] / 100, row["ap_open"]])
            for s in det["subs"]:
                subs.append([code, s["code"], s["name"], s["category"], s["cost"] / 100, s["billed"] / 100, s["ap_paid"] / 100, s["ap_out"] / 100])
        if "ap" in r.sections:
            sheets.append({"name": "AP by category", "rows": ap, "formats": ["text", "text", "cents", "cents", "int"], "widths": [10, 26, 15, 15, 12]})
        if "subjobs" in r.sections:
            sheets.append({"name": "Sub-jobs", "rows": subs, "formats": ["text", "text", "text", "text", *["cents"] * 4], "widths": [10, 12, 36, 10, *[15] * 4]})
    if d["history"]:
        months = sorted({h["as_of"] for hs in d["history"].values() for h in hs})
        trend = [["Job", *[m.isoformat() for m in months]]]
        for code, hs in d["history"].items():
            by = {h["as_of"]: h["under"] for h in hs}
            trend.append([code, *[(by[m] / 100) if m in by else None for m in months]])
        sheets.append({"name": "Underbilled by month", "rows": trend, "formats": ["text", *["cents"] * len(months)], "widths": [10, *[15] * len(months)]})
    sheets.append({"name": "About", "filter": False, "widths": [16, 80], "rows": [
        ["Item", "Value"], ["Report", r.title], ["Month-end", r.as_of.isoformat()], ["Jobs", ", ".join(r.job_codes or [])],
        ["Missing", ", ".join(d["missing"]) or "-"], ["Built by", user.name],
        ["Note", "Figures come straight from the stored CMiC export for this month-end; rules E1-E7 and P1-P2 (docs/RULES.md in BGI)."]]})
    audit(db, user, "cmic.report.export", r.title)
    db.commit()
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", r.title).strip("_")[:60] or "CMiC_report"
    return {"filename": f"{safe}_{r.as_of.isoformat()}.xlsx", "content_base64": base64.b64encode(write_workbook(sheets)).decode()}
