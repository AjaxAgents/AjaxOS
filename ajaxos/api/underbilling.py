"""Company underbilling routes: the month-end schedule, one job's figures, and loading CMiC's export.

ELI5: finance picks a month-end and sees the Adjusted Underbillings schedule built by the BGI
rules (services/underbilling_report.py) from CMiC's export for that month and the month before.
Clicking a job shows every formula with the numbers filled in and the AP split by category.
Executives and admins load the month's export (an .xlsx or .csv, or straight from BigQuery),
optionally the CFO's issued schedule to check against, and download the report as Excel.
"""
from __future__ import annotations

import base64
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from ..config import settings
from ..connectors import CONNECTORS
from ..connectors.bigquery import BigQueryError, UnsafeConnection
from ..db import get_session
from ..models import CmicExportLoad, IssuedSchedule, Project, User
from ..registry import user_allows
from ..security import require, visible_project_ids
from ..services import cmic_snapshots as cs
from ..services import underbilling_report as ub
from .common import audit

router = APIRouter(prefix="/api/company/underbilling", tags=["underbilling"])
TOOL = "underbilling"


def _month(db: Session, as_of: Optional[date]) -> date | None:
    """Which month-end to show: the one asked for (if loaded) or else the newest. None when no export is loaded."""
    months = cs.months(db)
    if not months:
        return None
    if as_of is None:
        return months[-1]
    if as_of not in months:
        raise HTTPException(404, f"No CMiC export is loaded for {as_of.isoformat()}.")
    return as_of


def _excel(j: ub.Job | None) -> dict | None:
    """The few figures the Excel download needs for one job (underbilled, cost, billed, contract, cash, failed checks)."""
    if j is None:
        return None
    return {"under": j.under, "cost": j.cost, "billed": j.billed, "contract": j.contract, "cash": j.cash,
            "failed": [k for k, ok in j.checks.items() if not ok]}


def _projects(db: Session, user: User) -> dict[str, int]:
    """CMiC job code -> AjaxOS project id, for the projects this person can open."""
    ids = visible_project_ids(db, user)
    return {p.cmic_job_code: p.id for p in db.exec(select(Project).where(col(Project.id).in_(ids))).all() if p.cmic_job_code}


@router.get("")
def schedule(as_of: Optional[date] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """The month-end underbilling schedule built from the stored CMiC export with the BGI rules, compared with last month
    and checked formula by formula."""
    month = _month(db, as_of)
    base = {"months": cs.months(db), "can_load": user_allows(user, TOOL, "write"),
            "bigquery": {"configured": CONNECTORS["cmic"].is_configured(), "table": settings.bigquery_underbilling_table}}
    if month is None:
        return base | {"as_of": None, "report": None}
    try:
        rep = cs.report(db, month)
    except ub.ReportError as exc:
        raise HTTPException(422, str(exc)) from exc
    links = _projects(db, user)
    sections = []
    for s in rep["sections"]:
        lines = [{k: v for k, v in ln.items() if k != "excel"} | {"excel": _excel(ln["excel"]), "project_id": links.get(ln["code"])}
                 for ln in s["lines"]]
        sections.append({k: v for k, v in s.items() if k != "lines"} | {"lines": lines})
    rep = {k: v for k, v in rep.items() if k not in ("lines", "sections")} | {"sections": sections}
    loads = db.exec(select(CmicExportLoad).order_by(col(CmicExportLoad.loaded_at).desc(), col(CmicExportLoad.id).desc()).limit(12)).all()
    return base | {"as_of": month, "report": rep, "loads": [cs.load_info(x) | {"active": x.active} for x in loads]}


@router.get("/jobs/{code}")
def job(code: str, as_of: Optional[date] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """One job's detail for the Underbilling page's drawer: figures, worked formulas, AP by category, sub-jobs, history."""
    month = _month(db, as_of)
    d = cs.job_detail(db, code, month) if month else None
    if d is None:
        raise HTTPException(404, "That job isn't in this month's CMiC export.")
    return d | {"project_id": _projects(db, user).get(code)}


class ExportUpload(BaseModel):
    """An uploaded CMiC month-end export: file name, the file itself (base64) and, optionally, which month-end it is."""
    filename: str = Field(max_length=200)
    content_base64: str
    as_of: Optional[date] = None


@router.post("/exports")
def upload_export(body: ExportUpload, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Load a month's CMiC export (the same UNDERBILLING_CASHPOSITION file BGI reads)."""
    try:
        raw = base64.b64decode(body.content_base64, validate=True)
    except ValueError as exc:
        raise HTTPException(422, "The file didn't arrive intact; try again.") from exc
    try:
        records, header, sheet = cs.records_from_file(body.filename, raw)
        load = cs.store_export(db, records, header, source="upload", loaded_by=user.name, filename=body.filename, sheet=sheet,
                               as_of=body.as_of, raw=raw)
    except ub.ReportError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc
    audit(db, user, "underbilling.load", f"{body.filename} {load.as_of}", None, {"jobs": load.jobs, "source": "upload"})
    db.commit()
    db.refresh(load)
    return cs.load_info(load)


@router.post("/refresh")
def refresh_from_bigquery(user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Read this month's report straight from BigQuery (read-only; see docs/BIGQUERY.md)."""
    connector = CONNECTORS["cmic"]
    if not connector.is_configured():
        raise HTTPException(400, "BigQuery isn't set up on this server yet (docs/BIGQUERY.md). Load the export file instead.")
    try:
        rows, columns, table = connector.read_underbilling_report()
        load = cs.store_export(db, rows, columns, source="bigquery", loaded_by=user.name, filename=table)
    except UnsafeConnection as exc:
        db.rollback()
        raise HTTPException(403, str(exc)) from exc
    except (BigQueryError, ub.ReportError) as exc:
        db.rollback()
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:  # Google's own errors carry useful text
        db.rollback()
        raise HTTPException(502, f"BigQuery said: {exc}") from exc
    audit(db, user, "underbilling.load", f"{table} {load.as_of}", None, {"jobs": load.jobs, "source": "bigquery"})
    db.commit()
    db.refresh(load)
    return cs.load_info(load)


class ScheduleUpload(BaseModel):
    """An uploaded issued schedule (the CFO's report): file name and its text."""
    filename: str = Field(max_length=200)
    text: str = Field(max_length=5_000_000)


@router.post("/schedules")
def upload_schedule(body: ScheduleUpload, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Load the CFO's issued schedule for a month, so it's checked against CMiC (X0, X1, S3, S4)."""
    try:
        s = cs.store_schedule(db, body.text, body.filename, user.name)
    except ub.ReportError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc
    audit(db, user, "underbilling.schedule", f"{body.filename} {s.as_of}")
    db.commit()
    return {"as_of": s.as_of, "filename": s.filename}


@router.delete("/schedules/{as_of}")
def remove_schedule(as_of: date, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Stop using the issued schedule loaded for a month-end (kept on file, just switched off)."""
    gone = 0
    for s in db.exec(select(IssuedSchedule).where(IssuedSchedule.as_of == as_of, IssuedSchedule.active == True)).all():  # noqa: E712
        s.active = False
        db.add(s)
        gone += 1
    if not gone:
        raise HTTPException(404, "No issued schedule is loaded for that month.")
    audit(db, user, "underbilling.schedule.remove", as_of.isoformat())
    db.commit()
    return {"removed": gone}


@router.get("/workbook")
def workbook(as_of: Optional[date] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """The month's report as an Excel file (sent as base64 so it also works in the browser preview)."""
    month = _month(db, as_of)
    if month is None:
        raise HTTPException(404, "No CMiC export is loaded yet.")
    rep = cs.report(db, month)
    exp = cs.export_for(db, month)[0]
    data = cs.workbook(rep, exp, user.name)
    audit(db, user, "underbilling.export", month.isoformat())
    db.commit()
    return {"filename": f"Underbilling_{month.isoformat()}.xlsx", "content_base64": base64.b64encode(data).decode()}
