"""Schedule routes: the Gantt data, progress updates, and recalculation (F9).

ELI5: `GET .../schedule` sends every activity and link so the browser can draw
the Gantt chart. When a superintendent or scheduler updates progress ("Drywall L2
is 40% done"), we save it and immediately re-run the CPM engine so every date and
float value downstream is correct a split second later - no waiting for a
scheduler to press F9 in P6.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import Activity, ActivityLink, User
from ..registry import allows
from ..security import current_user, load_project, require
from ..services.cpm import ScheduleLoopError, recompute_project
from ..services.status_report import schedule_summary
from .common import apply_changes, audit, today

router = APIRouter(prefix="/api/projects/{pid}", tags=["schedule"])


@router.get("/schedule")
def get_schedule(pid: int, user: User = Depends(require("schedule")), db: Session = Depends(get_session)) -> dict:
    """A project's whole schedule for the Gantt: every activity, the links between them, and a summary (finish date,
    critical path, float)."""
    p = load_project(db, user, pid)
    acts = db.exec(select(Activity).where(Activity.project_id == pid).order_by(Activity.sort_order)).all()
    links = db.exec(select(ActivityLink).where(ActivityLink.project_id == pid)).all()
    summary = schedule_summary(db, p, today())
    summary.pop("lookahead", None)
    return {
        "data_date": today(),
        "project_start": p.start_date,
        "contract_completion": p.contract_completion,
        "activities": [a.model_dump() for a in acts],
        "links": [{"pred": ln.predecessor_id, "succ": ln.successor_id, "kind": ln.kind, "lag": ln.lag_days} for ln in links],
        "summary": summary,
        "can_edit": allows(user.role, "schedule", "write") or allows(user.role, "lookahead", "write"),
    }


class ProgressBody(BaseModel):
    """A progress update for one activity: % complete, days remaining, actual start and finish."""
    pct_complete: Optional[float] = None
    remaining_days: Optional[int] = None
    actual_start: Optional[date] = None
    actual_finish: Optional[date] = None


@router.patch("/activities/{aid}")
def update_progress(pid: int, aid: int, body: ProgressBody, user: User = Depends(current_user),
                    db: Session = Depends(get_session)) -> dict:
    """Record progress on one activity, then recalculate the whole schedule."""
    if not (allows(user.role, "schedule", "write") or allows(user.role, "lookahead", "write")):
        raise HTTPException(403, "Your role can't update schedule progress.")
    p = load_project(db, user, pid)
    act = db.get(Activity, aid)
    if act is None or act.project_id != pid:
        raise HTTPException(404, "Activity not found.")
    changes = body.model_dump(exclude_unset=True)
    if "pct_complete" in changes and changes["pct_complete"] is not None:
        pct = max(0.0, min(100.0, float(changes["pct_complete"])))
        changes["pct_complete"] = pct
        # Keep the dates consistent with the percentage, the way P6 does.
        if pct > 0 and not act.actual_start and "actual_start" not in changes:
            changes["actual_start"] = today()
        if pct >= 100 and not act.actual_finish and "actual_finish" not in changes:
            changes["actual_finish"] = today()
        if pct < 100 and "remaining_days" not in changes:
            changes["remaining_days"] = max(1, round(act.duration_days * (100 - pct) / 100))
    if changes.get("actual_finish"):
        changes["pct_complete"], changes["remaining_days"] = 100.0, 0
    changed = apply_changes(act, changes, {"pct_complete", "remaining_days", "actual_start", "actual_finish"})
    db.add(act)
    audit(db, user, "activity.progress", f"{act.code} {act.name}", pid, changed)
    db.commit()
    try:
        recompute_project(db, p, today())
    except ScheduleLoopError as exc:
        raise HTTPException(422, str(exc)) from exc
    db.refresh(act)
    return {"activity": act.model_dump(), "changed": changed}


@router.post("/schedule/recalculate")
def recalculate(pid: int, user: User = Depends(require("schedule", "write")), db: Session = Depends(get_session)) -> dict:
    """Re-run the critical-path maths (CPM) on the whole schedule after changes. Refuses if the activity links go round
    in a loop."""
    p = load_project(db, user, pid)
    try:
        result = recompute_project(db, p, today())
    except ScheduleLoopError as exc:
        raise HTTPException(422, str(exc)) from exc
    audit(db, user, "schedule.recalculate", p.number, pid)
    db.commit()
    return {"finish": result.finish, "open_starts": len(result.open_starts), "open_finishes": len(result.open_finishes),
            "out_of_sequence": len(result.out_of_sequence)}
