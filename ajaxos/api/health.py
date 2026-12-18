"""Submittal & RFI health routes: the live exception report, saved reviews, and the project's own lists.

ELI5: ask "which submittals and RFIs threaten the work right now?" and get the answer sorted by
urgency (services/submittal_health.py has the rules). Save a review to compare weeks or months.

The tool reads three lists - schedule, submittals, RFIs - and each one comes either LIVE from its system (Procore,
P6) or from the project's own LIST kept here (rule SRH-7). A list can be filled three ways, all ending up the same:
  - a CSV export uploaded on the page          POST /imports/{kind}
  - rows pushed as JSON by another system       PUT  /lists/{kind}     (the hook for integrations and scripts)
  - rows typed in or deleted one at a time       POST /lists/{kind}/rows, DELETE /lists/{kind}/rows/{id}
Lists never touch the live Procore/P6 records.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from ..config import settings
from ..connectors import CONNECTORS
from ..db import get_session
from ..models import RFI, Activity, HealthImport, HealthSnapshot, Project, Submittal, User, utcnow
from ..security import load_project, require
from ..services import submittal_health as sh
from .common import audit, today

router = APIRouter(prefix="/api/projects/{pid}/health", tags=["submittal health"])
TOOL = "submittal_health"
MAX_CSV_BYTES = 5_000_000


def _imports(db: Session, pid: int) -> dict[str, HealthImport]:
    """The project's own lists (schedule, submittals, RFIs) kept for this tool, by kind."""
    return {i.kind: i for i in db.exec(select(HealthImport).where(HealthImport.project_id == pid)).all()}


def live_available() -> dict[str, bool]:
    """SRH-7: which lists can be read live right now - their system is connected, or demo data stands in for it."""
    def up(keys: tuple[str, ...]) -> bool:
        """Is any of these connectors set up (or is this the demo)?"""
        return settings.demo_mode or any(CONNECTORS[k].is_configured() for k in keys if k in CONNECTORS)
    return {k: up(sh.LIST_SYSTEMS[k]) for k in sh.LISTS}


def resolve_sources(lists: dict[str, HealthImport], source: Optional[str], picks: dict[str, Optional[str]]) -> dict[str, str]:
    """Where each list comes from for this report: the SRH-7 default, or a person's choice per list.

    Older links pass source=ajaxos (everything live) or source=import (everything from lists, except the schedule,
    which stays live when the project has no schedule list of its own); a per-list choice wins over both.
    """
    if source == "ajaxos":
        chosen = {k: "live" for k in sh.LISTS}
    elif source == "import":
        chosen = {k: "list" for k in sh.LISTS}
        if "schedule" not in lists:
            chosen["schedule"] = "live"
    else:
        chosen = sh.default_sources(live_available())
    chosen.update({k: v for k, v in picks.items() if v in ("live", "list")})
    return chosen


def build(db: Session, project: Project, sources: dict[str, str], asof: date, lookahead: int, review_days: int) -> dict:
    """Run the health rules on each list from the source chosen for it (live records or the project's own list)."""
    lists = _imports(db, project.id)
    acts = db.exec(select(Activity).where(Activity.project_id == project.id)).all()
    subs = db.exec(select(Submittal).where(Submittal.project_id == project.id)).all() if sources["submittals"] == "live" else []
    rfis = db.exec(select(RFI).where(RFI.project_id == project.id)).all() if sources["rfis"] == "live" else []
    live = dict(zip(sh.LISTS, sh.rows_from_records(acts, subs, rfis)))
    rows = [live[k] if sources[k] == "live" else list((lists[k].rows if k in lists else None) or []) for k in sh.LISTS]
    report = sh.analyze(*rows, asof=asof, lookahead=lookahead, review_days=review_days)
    report["sources"] = sources
    report["source"] = sh.source_label(sources)
    return report


def _check_params(source: Optional[str], lookahead: int, review_days: int) -> None:
    """Refuse nonsense settings: an unknown source, a look-ahead outside 1-365 days, a review allowance outside 0-180."""
    if source not in (None, "", "auto", "ajaxos", "import"):
        raise HTTPException(422, "source must be 'auto', 'ajaxos' or 'import'.")
    if not (1 <= lookahead <= 365) or not (0 <= review_days <= 180):
        raise HTTPException(422, "Look-ahead must be 1-365 days and review allowance 0-180 days.")


def list_out(i: HealthImport) -> dict:
    """A project list's summary for the page: which list, how many rows, where it came from, when and by whom."""
    return {"kind": i.kind, "filename": i.filename, "rows": len(i.rows or []), "via": i.via or "csv",
            "imported_at": i.imported_at, "imported_by": i.imported_by}


def snapshot_out(s: HealthSnapshot) -> dict:
    """A saved health snapshot without its bulky stored copy of every row."""
    return s.model_dump(exclude={"payload"})


@router.get("")
def report(pid: int, source: Optional[str] = None, schedule: Optional[str] = None, submittals: Optional[str] = None,
           rfis: Optional[str] = None, asof: Optional[date] = None, lookahead: int = 42, review_days: int = 14,
           user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """The Submittal & RFI Health report for a project: every open item scored for how urgently it threatens the work it
    feeds (rules SRH-1..6), where each list came from (SRH-7, or ?schedule=live|list&submittals=..&rfis=..), the
    project's own lists, and saved reviews."""
    p = load_project(db, user, pid)
    _check_params(source, lookahead, review_days)
    lists = _imports(db, pid)
    sources = resolve_sources(lists, source, {"schedule": schedule, "submittals": submittals, "rfis": rfis})
    out = build(db, p, sources, asof or today(), lookahead, review_days)
    out["live_available"] = live_available()
    out["imports"] = [list_out(i) for i in lists.values()]
    snaps = db.exec(select(HealthSnapshot).where(HealthSnapshot.project_id == pid).order_by(HealthSnapshot.review_date, HealthSnapshot.id)).all()
    out["snapshots"] = [snapshot_out(s) for s in snaps]
    return out


@router.get("/summary")
def summary(pid: int, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """Small version for the Project Home widget: each list from its default source (SRH-7), default settings."""
    p = load_project(db, user, pid)
    r = build(db, p, resolve_sources(_imports(db, pid), None, {}), today(), 42, 14)
    return {k: r[k] for k in ("health_index", "counts", "open_submittals", "open_rfis", "asof", "source")} | {"top": r["issues"][:6]}


class SnapshotBody(BaseModel):
    """What 'Save review' sends: which date, the look-ahead and review allowance, and where each list comes from."""
    source: Optional[str] = None
    sources: dict[str, str] = Field(default_factory=dict)  # {"schedule": "live", "submittals": "list", ...}
    asof: Optional[date] = None
    lookahead: int = 42
    review_days: int = 14


@router.post("/snapshots")
def save_snapshot(pid: int, body: SnapshotBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Freeze the health report for a review date so it can be compared with later weeks (the trend line). Saving again
    for the same date and the same sources replaces that day's review instead of adding a second one."""
    p = load_project(db, user, pid)
    _check_params(body.source, body.lookahead, body.review_days)
    asof = body.asof or today()
    sources = resolve_sources(_imports(db, pid), body.source, body.sources)
    r = build(db, p, sources, asof, body.lookahead, body.review_days)
    label = sh.source_label(sources)
    for old in db.exec(select(HealthSnapshot).where(HealthSnapshot.project_id == pid, HealthSnapshot.review_date == asof,
                                                    HealthSnapshot.data_source == label)).all():
        db.delete(old)
    snap = HealthSnapshot(project_id=pid, review_date=asof, created_by=user.name, data_source=label,
                          lookahead_days=body.lookahead, review_days=body.review_days, health_index=r["health_index"],
                          critical=r["counts"]["Critical"], at_risk=r["counts"]["At risk"], watch=r["counts"]["Watch"],
                          data_gaps=r["counts"]["Data gap"], open_submittals=r["open_submittals"], open_rfis=r["open_rfis"],
                          payload=r)
    db.add(snap)
    db.flush()
    audit(db, user, "health.snapshot", f"{p.number} {asof.isoformat()}", pid, {"health_index": r["health_index"], "source": label})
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


# --------------------------------------------------------------------------- the project's own lists


def _kind(kind: str) -> str:
    """Refuse anything but the three lists with a 404 naming them."""
    if kind not in sh.LISTS:
        raise HTTPException(404, f"Unknown list. Use one of: {', '.join(sh.LISTS)}.")
    return kind


def _replace_list(db: Session, user: User, p: Project, kind: str, rows: list[dict], via: str, filename: str = "") -> HealthImport:
    """Swap in a new copy of one list for this project, noting how it arrived and who sent it. Caller audits and commits."""
    existing = _imports(db, p.id).get(kind)
    if existing:
        db.delete(existing)
        db.flush()
    item = HealthImport(project_id=p.id, kind=kind, filename=filename, rows=rows, imported_by=user.name, via=via)
    db.add(item)
    return item


class ImportBody(BaseModel):
    """An uploaded CSV: its file name and its text."""
    filename: str = Field(default="", max_length=200)
    text: str


@router.post("/imports/{kind}")
def import_csv(pid: int, kind: str, body: ImportBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Replace this project's schedule, submittal log or RFI log with a CSV file."""
    p = load_project(db, user, pid)
    if len(body.text.encode("utf-8")) > MAX_CSV_BYTES:
        raise HTTPException(413, "That file is larger than 5 MB.")
    try:
        rows = sh.parse_csv(body.text, kind)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    _replace_list(db, user, p, kind, rows, "csv", body.filename)
    audit(db, user, "health.import", f"{p.number} {kind}", pid, {"rows": len(rows), "file": body.filename})
    db.commit()
    return {"kind": kind, "rows": len(rows)}


@router.delete("/imports")
def clear_imports(pid: int, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Forget all of this project's own lists, so the report goes back to the live records."""
    p = load_project(db, user, pid)
    gone = list(_imports(db, pid).values())
    for i in gone:
        db.delete(i)
    audit(db, user, "health.import.clear", p.number, pid, {"lists": [i.kind for i in gone]})
    db.commit()
    return {"cleared": len(gone)}


@router.get("/lists/{kind}")
def get_list(pid: int, kind: str, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """One of the project's own lists, every row, plus where it came from (empty rows when there's none yet)."""
    load_project(db, user, pid)
    item = _imports(db, pid).get(_kind(kind))
    meta = list_out(item) if item else {"kind": kind, "filename": "", "rows": 0, "via": "", "imported_at": None, "imported_by": ""}
    return meta | {"columns": sh.FIELDS[kind], "id_field": sh.ID_FIELD[kind], "items": list((item.rows if item else None) or [])}


class ListBody(BaseModel):
    """A whole list pushed as JSON by another system (or a script): the rows, and optionally where they came from."""
    rows: list[Any]
    filename: str = Field(default="", max_length=200)


@router.put("/lists/{kind}")
def put_list(pid: int, kind: str, body: ListBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Replace one of the project's lists with rows sent as JSON - the same columns as the CSV templates, every row with
    a unique ID. This is the door for integrations and scripts that already have the data (e.g. a Procore or P6 export
    job) to feed the tool without a person uploading files. Audited like a CSV import."""
    p = load_project(db, user, pid)
    try:
        rows = sh.clean_rows(body.rows, _kind(kind))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    _replace_list(db, user, p, kind, rows, "api", body.filename)
    audit(db, user, "health.list.put", f"{p.number} {kind}", pid, {"rows": len(rows), "from": body.filename})
    db.commit()
    return {"kind": kind, "rows": len(rows)}


class RowBody(BaseModel):
    """One row typed in on the page (the same columns as the CSV template for that list)."""
    row: dict[str, Any]


@router.post("/lists/{kind}/rows")
def add_row(pid: int, kind: str, body: RowBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Add one row to a project list by hand (a missing activity, a submittal not in the export yet). Its ID must be
    new in that list."""
    p = load_project(db, user, pid)
    item = _imports(db, pid).get(_kind(kind))
    rows = list((item.rows if item else None) or [])
    try:
        new = sh.clean_rows([body.row], kind)[0]
        sh.clean_rows([*rows, new], kind)  # the ID must not repeat one already there
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if item is None:
        item = HealthImport(project_id=pid, kind=kind, rows=[], imported_by=user.name, via="typed")
    item.rows, item.via, item.imported_by, item.imported_at = [*rows, new], "typed", user.name, utcnow()
    db.add(item)
    audit(db, user, "health.list.add", f"{p.number} {kind} {new[sh.ID_FIELD[kind]]}", pid)
    db.commit()
    return {"kind": kind, "rows": len(item.rows), "row": new}


@router.delete("/lists/{kind}/rows/{row_id:path}")
def delete_row(pid: int, kind: str, row_id: str, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Take one row out of a project list by its ID. The list's other rows stay."""
    p = load_project(db, user, pid)
    item = _imports(db, pid).get(_kind(kind))
    rows = list((item.rows if item else None) or [])
    keep = [r for r in rows if r.get(sh.ID_FIELD[kind]) != row_id]
    if len(keep) == len(rows):
        raise HTTPException(404, "That row isn't in the list.")
    item.rows, item.imported_by, item.imported_at = keep, user.name, utcnow()
    db.add(item)
    audit(db, user, "health.list.delete", f"{p.number} {kind} {row_id}", pid)
    db.commit()
    return {"kind": kind, "rows": len(keep)}


@router.get("/templates")
def templates(pid: int, user: User = Depends(require(TOOL))) -> dict:
    """The columns each list needs (the page turns these into downloadable CSV templates and the add-a-row form)."""
    return {"fields": sh.FIELDS, "id_field": sh.ID_FIELD}
