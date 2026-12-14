"""Status Report routes: build one live, or freeze a snapshot for the record.

ELI5: "live" means "work it out from the latest data right now". A "snapshot" is
a frozen copy saved with a date - last month's report must never change just
because this month's numbers did.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import ReportSnapshot, User
from ..registry import allows
from ..security import load_project, require
from ..services.status_report import build_report
from .common import audit, today

router = APIRouter(prefix="/api/projects/{pid}/status-report", tags=["reports"])

MONEY_CHECKS = {"FIN-1", "FIN-2", "FIN-3"}


def redact(report: dict, user: User) -> dict:
    """Remove the money for people whose role can't open Budget.

    ELI5: the same report is built for everyone, then the dollar figures are cut out
    before it's sent to someone who isn't allowed to see job cost (e.g. a viewer).
    """
    if allows(user.role, "budget"):
        return report
    report = dict(report)
    report["financial"] = None
    report["checks"] = [c for c in report.get("checks", []) if c["id"] not in MONEY_CHECKS]
    report["checks_passed"] = sum(1 for c in report["checks"] if c["ok"])
    report["health"] = {**report["health"], "reasons": [r for r in report["health"]["reasons"] if "$" not in r]}
    return report


@router.get("")
def live_report(pid: int, user: User = Depends(require("status_report")), db: Session = Depends(get_session)) -> dict:
    """The status report for a project, worked out right now, with money hidden from roles that can't see the budget."""
    p = load_project(db, user, pid)
    return redact(build_report(db, p, today()), user)


class SnapshotBody(BaseModel):
    """What 'Save snapshot' sends: on-demand or monthly, and an optional title."""
    kind: str = "on_demand"
    title: str = ""


@router.post("/snapshots")
def take_snapshot(pid: int, body: SnapshotBody, user: User = Depends(require("status_report", "write")),
                  db: Session = Depends(get_session)) -> dict:
    """Freeze today's status report (on demand, or as the monthly report) so it can be read later exactly as it was."""
    p = load_project(db, user, pid)
    payload = jsonable_encoder(build_report(db, p, today()))
    d = today()
    title = body.title or (f"{d:%B %Y} monthly report" if body.kind == "monthly" else f"Snapshot {d:%b %d, %Y}")
    snap = ReportSnapshot(project_id=pid, created_by=user.name, kind=body.kind, title=title, payload=payload)
    db.add(snap)
    db.flush()
    audit(db, user, "report.snapshot", title, pid)
    db.commit()
    db.refresh(snap)
    return {"id": snap.id, "title": snap.title, "created_at": snap.created_at, "kind": snap.kind}


@router.get("/snapshots")
def list_snapshots(pid: int, user: User = Depends(require("status_report")), db: Session = Depends(get_session)) -> list[dict]:
    """A project's saved status reports, newest first, with their overall health."""
    load_project(db, user, pid)
    snaps = db.exec(select(ReportSnapshot).where(ReportSnapshot.project_id == pid).order_by(col(ReportSnapshot.created_at).desc())).all()
    return [{"id": s.id, "title": s.title, "created_at": s.created_at, "kind": s.kind, "created_by": s.created_by,
             "health": (s.payload or {}).get("health", {}).get("status")} for s in snaps]


@router.get("/snapshots/{sid}")
def get_snapshot(pid: int, sid: int, user: User = Depends(require("status_report")), db: Session = Depends(get_session)) -> dict:
    """Open one saved status report, exactly as it was when saved (money hidden from roles that can't see it)."""
    load_project(db, user, pid)
    s = db.get(ReportSnapshot, sid)
    if s is None or s.project_id != pid:
        raise HTTPException(404, "Snapshot not found.")
    return {"id": s.id, "title": s.title, "created_at": s.created_at, "kind": s.kind, "created_by": s.created_by,
            "report": redact(s.payload or {}, user)}
