"""Submittal & RFI health routes: the live exception report, saved reviews, and CSV imports.

ELI5: ask "which submittals and RFIs threaten the work right now?" and get the answer sorted by
urgency (services/submittal_health.py has the rules). Save a review to compare weeks or months.
Load a job's own CSV exports to test them, kept apart from the live Procore/P6 records.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from ..db import get_session
from ..models import RFI, Activity, HealthImport, HealthSnapshot, Project, Submittal, User
from ..security import load_project, require
from ..services import submittal_health as sh
from .common import audit, today

router = APIRouter(prefix="/api/projects/{pid}/health", tags=["submittal health"])
TOOL = "submittal_health"
MAX_CSV_BYTES = 5_000_000


def _imports(db: Session, pid: int) -> dict[str, HealthImport]:
    """The CSV lists someone imported for this project (submittals, RFIs, schedule), by kind."""
    return {i.kind: i for i in db.exec(select(HealthImport).where(HealthImport.project_id == pid)).all()}


def build(db: Session, project: Project, source: str, asof: date, lookahead: int, review_days: int) -> dict:
    """Run the health rules on either the live records or the imported files."""
    acts = db.exec(select(Activity).where(Activity.project_id == project.id)).all()
    if source == "import":
        imports = {k: i.rows or [] for k, i in _imports(db, project.id).items()}
        rows = sh.rows_from_imports(imports, acts)
    else:
        subs = db.exec(select(Submittal).where(Submittal.project_id == project.id)).all()
        rfis = db.exec(select(RFI).where(RFI.project_id == project.id)).all()
        rows = sh.rows_from_records(acts, subs, rfis)
    report = sh.analyze(*rows, asof=asof, lookahead=lookahead, review_days=review_days)
    report["source"] = source
    return report


def _check_params(source: str, lookahead: int, review_days: int) -> None:
    """Refuse nonsense settings: the data source must be AjaxOS or an import, the look-ahead 1-365 days, the review
    allowance 0-180 days."""
    if source not in ("ajaxos", "import"):
        raise HTTPException(422, "source must be 'ajaxos' or 'import'.")
    if not (1 <= lookahead <= 365) or not (0 <= review_days <= 180):
        raise HTTPException(422, "Look-ahead must be 1-365 days and review allowance 0-180 days.")


def snapshot_out(s: HealthSnapshot) -> dict:
    """A saved health snapshot without its bulky stored copy of every row."""
    return s.model_dump(exclude={"payload"})


@router.get("")
def report(pid: int, source: str = "ajaxos", asof: Optional[date] = None, lookahead: int = 42, review_days: int = 14,
           user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """The Submittal & RFI Health report for a project: every open item scored for how urgently it threatens the work it
    feeds (rules SRH-1..6), plus imports and saved snapshots."""
    p = load_project(db, user, pid)
    _check_params(source, lookahead, review_days)
    out = build(db, p, source, asof or today(), lookahead, review_days)
    out["imports"] = [{"kind": i.kind, "filename": i.filename, "rows": len(i.rows or []), "imported_at": i.imported_at,
                       "imported_by": i.imported_by} for i in _imports(db, pid).values()]
    snaps = db.exec(select(HealthSnapshot).where(HealthSnapshot.project_id == pid).order_by(HealthSnapshot.review_date, HealthSnapshot.id)).all()
    out["snapshots"] = [snapshot_out(s) for s in snaps]
    return out


@router.get("/summary")
def summary(pid: int, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """Small version for the Project Home widget: live records, default settings."""
    p = load_project(db, user, pid)
    r = build(db, p, "ajaxos", today(), 42, 14)
    return {k: r[k] for k in ("health_index", "counts", "open_submittals", "open_rfis", "asof")} | {"top": r["issues"][:6]}


class SnapshotBody(BaseModel):
    """What 'Save snapshot' sends: which data, which date, the look-ahead and review allowance."""
    source: str = "ajaxos"
    asof: Optional[date] = None
    lookahead: int = 42
    review_days: int = 14


@router.post("/snapshots")
def save_snapshot(pid: int, body: SnapshotBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Freeze today's health report so it can be compared with later weeks (the trend line)."""
    p = load_project(db, user, pid)
    _check_params(body.source, body.lookahead, body.review_days)
    asof = body.asof or today()
    r = build(db, p, body.source, asof, body.lookahead, body.review_days)
    snap = HealthSnapshot(project_id=pid, review_date=asof, created_by=user.name, data_source=body.source,
                          lookahead_days=body.lookahead, review_days=body.review_days, health_index=r["health_index"],
                          critical=r["counts"]["Critical"], at_risk=r["counts"]["At risk"], watch=r["counts"]["Watch"],
                          data_gaps=r["counts"]["Data gap"], open_submittals=r["open_submittals"], open_rfis=r["open_rfis"],
                          payload=r)
    db.add(snap)
    db.flush()
    audit(db, user, "health.snapshot", f"{p.number} {asof.isoformat()}", pid, {"health_index": r["health_index"], "source": body.source})
    db.commit()
    db.refresh(snap)
    return snapshot_out(snap)


@router.delete("/snapshots/{sid}")
def delete_snapshot(pid: int, sid: int, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Remove one saved health snapshot."""
    p = load_project(db, user, pid)
    snap = db.get(HealthSnapshot, sid)
    if snap is None or snap.project_id != pid:
        raise HTTPException(404, "Snapshot not found.")
    db.delete(snap)
    audit(db, user, "health.snapshot.delete", f"{p.number} {snap.review_date.isoformat()}", pid)
    db.commit()
    return {"ok": True}


class ImportBody(BaseModel):
    """An uploaded CSV: its file name and its text."""
    filename: str = Field(default="", max_length=200)
    text: str


@router.post("/imports/{kind}")
def import_csv(pid: int, kind: str, body: ImportBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Replace this project's imported schedule, submittal log or RFI log with a CSV file."""
    p = load_project(db, user, pid)
    if len(body.text.encode("utf-8")) > MAX_CSV_BYTES:
        raise HTTPException(413, "That file is larger than 5 MB.")
    try:
        rows = sh.parse_csv(body.text, kind)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    existing = _imports(db, pid).get(kind)
    if existing:
        db.delete(existing)
    db.add(HealthImport(project_id=pid, kind=kind, filename=body.filename, rows=rows, imported_by=user.name))
    audit(db, user, "health.import", f"{p.number} {kind}", pid, {"rows": len(rows), "file": body.filename})
    db.commit()
    return {"kind": kind, "rows": len(rows)}


@router.delete("/imports")
def clear_imports(pid: int, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Forget every imported CSV for this project, so the report goes back to AjaxOS's own data."""
    p = load_project(db, user, pid)
    gone = list(_imports(db, pid).values())
    for i in gone:
        db.delete(i)
    audit(db, user, "health.import.clear", p.number, pid, {"lists": [i.kind for i in gone]})
    db.commit()
    return {"cleared": len(gone)}


@router.get("/templates")
def templates(pid: int, user: User = Depends(require(TOOL))) -> dict:
    """The columns each CSV needs (the page turns these into downloadable templates)."""
    return {"fields": sh.FIELDS, "id_field": sh.ID_FIELD}

