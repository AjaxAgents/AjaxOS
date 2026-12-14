"""Project-management routes: Submittals and RFIs (Procore's two busiest tools).

ELI5: list them, open one, create one, change one. Each submittal is also checked
against the schedule ("will it arrive before the work it's for?") so the register
can show a red "at risk" badge - something Procore alone can't tell you, because
it doesn't know the schedule.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, func, select

from ..db import get_session
from ..models import RFI, Activity, Submittal, User
from ..security import load_project, require
from ..services.status_report import procurement_risk
from .common import apply_changes, audit, row, today

router = APIRouter(prefix="/api/projects/{pid}", tags=["project management"])


def _acts(db: Session, pid: int) -> dict[int, Activity]:
    """Every activity in a project's schedule, by id - so submittals and RFIs can show the work they feed."""
    return {a.id: a for a in db.exec(select(Activity).where(Activity.project_id == pid)).all()}


def submittal_out(s: Submittal, acts: dict[int, Activity], d: date) -> dict:
    """One submittal ready for the page: its fields plus the work it feeds, its procurement risk, and whether it's
    overdue to submit or late back from design."""
    act = acts.get(s.activity_id) if s.activity_id else None
    risk = procurement_risk(s, act, d)
    overdue = s.status in ("Draft", "Open", "Revise & Resubmit") and s.submit_by is not None and s.submit_by < d
    late_design = s.status == "Submitted" and s.due_from_design is not None and s.due_from_design < d
    return row(
        s,
        activity_code=act.code if act else None,
        activity_name=act.name if act else None,
        activity_start=(act.actual_start or act.early_start) if act else None,
        activity_critical=act.is_critical if act else False,
        risk=risk,
        at_risk=bool(risk and risk["at_risk"]),
        overdue=overdue or late_design,
        days_in_court=(d - s.sent_to_design).days if s.status == "Submitted" and s.sent_to_design else None,
    )


@router.get("/submittals")
def list_submittals(pid: int, user: User = Depends(require("submittals")), db: Session = Depends(get_session)) -> list[dict]:
    """A project's submittal register, by spec section."""
    load_project(db, user, pid)
    acts, d = _acts(db, pid), today()
    subs = db.exec(select(Submittal).where(Submittal.project_id == pid).order_by(Submittal.spec_section, Submittal.number)).all()
    return [submittal_out(s, acts, d) for s in subs]


@router.get("/submittals/{sid}")
def get_submittal(pid: int, sid: int, user: User = Depends(require("submittals")), db: Session = Depends(get_session)) -> dict:
    """One submittal with its linked activity and risk."""
    load_project(db, user, pid)
    s = db.get(Submittal, sid)
    if s is None or s.project_id != pid:
        raise HTTPException(404, "Submittal not found.")
    return submittal_out(s, _acts(db, pid), today())


class SubmittalBody(BaseModel):
    """What creating or editing a submittal sends (spec section, title, type, status, dates, lead time, linked
    activity...)."""
    spec_section: Optional[str] = None
    title: Optional[str] = None
    kind: Optional[str] = None
    status: Optional[str] = None
    ball_in_court: Optional[str] = None
    responsible_company: Optional[str] = None
    submit_by: Optional[date] = None
    sent_to_design: Optional[date] = None
    due_from_design: Optional[date] = None
    returned: Optional[date] = None
    lead_time_days: Optional[int] = None
    activity_id: Optional[int] = None
    description: Optional[str] = None


EDITABLE_SUB = set(SubmittalBody.model_fields)


@router.post("/submittals")
def create_submittal(pid: int, body: SubmittalBody, user: User = Depends(require("submittals", "write")),
                     db: Session = Depends(get_session)) -> dict:
    """Add a submittal. It gets the next number in its spec section, and the change is audited."""
    load_project(db, user, pid)
    if not body.title or not body.spec_section:
        raise HTTPException(422, "A submittal needs a spec section and a title.")
    section_no = body.spec_section[:8]
    n = db.exec(select(func.count()).select_from(Submittal).where(Submittal.project_id == pid,
                                                                    Submittal.spec_section == body.spec_section)).one()
    s = Submittal(project_id=pid, number=f"{section_no}-{n + 1:03d}", title=body.title, spec_section=body.spec_section,
                  status="Draft", source="ajaxos")
    apply_changes(s, body.model_dump(exclude_unset=True, exclude={"title", "spec_section"}), EDITABLE_SUB)
    if s.activity_id and s.activity_id not in _acts(db, pid):
        raise HTTPException(422, "That activity isn't on this project's schedule.")
    if s.activity_id and not s.required_on_site:
        act = db.get(Activity, s.activity_id)
        start = act.actual_start or act.early_start
        s.required_on_site = start - timedelta(days=5) if start else None
    db.add(s)
    db.flush()
    audit(db, user, "submittal.create", s.number, pid)
    db.commit()
    db.refresh(s)
    return submittal_out(s, _acts(db, pid), today())


@router.patch("/submittals/{sid}")
def update_submittal(pid: int, sid: int, body: SubmittalBody, user: User = Depends(require("submittals", "write")),
                     db: Session = Depends(get_session)) -> dict:
    """Change a submittal (status, dates, who has it...). Each changed field goes in the audit trail."""
    load_project(db, user, pid)
    s = db.get(Submittal, sid)
    if s is None or s.project_id != pid:
        raise HTTPException(404, "Submittal not found.")
    changes = body.model_dump(exclude_unset=True)
    # Moving to "Submitted" starts the design team's clock if nobody set dates.
    if changes.get("status") == "Submitted" and not s.sent_to_design and "sent_to_design" not in changes:
        changes["sent_to_design"] = today()
        changes.setdefault("due_from_design", today() + timedelta(days=14))
    if changes.get("status") in ("Approved", "Approved as Noted", "Rejected", "Revise & Resubmit") and not s.returned:
        changes.setdefault("returned", today())
    changed = apply_changes(s, changes, EDITABLE_SUB)
    db.add(s)
    audit(db, user, "submittal.update", s.number, pid, changed)
    db.commit()
    db.refresh(s)
    return submittal_out(s, _acts(db, pid), today())


# --------------------------------------------------------------------------- RFIs


def rfi_out(r: RFI, acts: dict[int, Activity], d: date) -> dict:
    """One RFI ready for the page: its fields plus the work it affects, how many days it has been open and whether it's
    overdue."""
    act = acts.get(r.activity_id) if r.activity_id else None
    return row(r, activity_code=act.code if act else None, activity_name=act.name if act else None,
               activity_critical=act.is_critical if act else False,
               days_open=((r.closed or d) - r.created).days if r.created else None,
               overdue=r.status == "Open" and r.due is not None and r.due < d)


@router.get("/rfis")
def list_rfis(pid: int, user: User = Depends(require("rfis")), db: Session = Depends(get_session)) -> list[dict]:
    """A project's RFIs, newest first."""
    load_project(db, user, pid)
    acts, d = _acts(db, pid), today()
    return [rfi_out(r, acts, d) for r in db.exec(select(RFI).where(RFI.project_id == pid).order_by(RFI.number.desc())).all()]


@router.get("/rfis/{rid}")
def get_rfi(pid: int, rid: int, user: User = Depends(require("rfis")), db: Session = Depends(get_session)) -> dict:
    """One RFI with the work it affects."""
    load_project(db, user, pid)
    r = db.get(RFI, rid)
    if r is None or r.project_id != pid:
        raise HTTPException(404, "RFI not found.")
    return rfi_out(r, _acts(db, pid), today())


class RFIBody(BaseModel):
    """What creating or editing an RFI sends (subject, question, answer, status, who has it, due date, cost/schedule
    impact...)."""
    subject: Optional[str] = None
    question: Optional[str] = None
    answer: Optional[str] = None
    status: Optional[str] = None
    ball_in_court: Optional[str] = None
    assignee: Optional[str] = None
    due: Optional[date] = None
    spec_section: Optional[str] = None
    drawing_ref: Optional[str] = None
    location: Optional[str] = None
    cost_impact: Optional[str] = None
    cost_impact_cents: Optional[int] = None
    schedule_impact: Optional[str] = None
    schedule_impact_days: Optional[int] = None
    activity_id: Optional[int] = None


EDITABLE_RFI = set(RFIBody.model_fields)


@router.post("/rfis")
def create_rfi(pid: int, body: RFIBody, user: User = Depends(require("rfis", "write")), db: Session = Depends(get_session)) -> dict:
    """Ask a new RFI: it gets the next number, today's date and your name."""
    load_project(db, user, pid)
    if not body.subject:
        raise HTTPException(422, "An RFI needs a subject.")
    last = db.exec(select(func.max(RFI.number)).where(RFI.project_id == pid)).one() or 0
    r = RFI(project_id=pid, number=last + 1, subject=body.subject, created=today(), created_by=user.name,
            due=today() + timedelta(days=7), status="Open", source="ajaxos")
    apply_changes(r, body.model_dump(exclude_unset=True, exclude={"subject"}), EDITABLE_RFI)
    r.ball_in_court = r.ball_in_court or r.assignee
    db.add(r)
    db.flush()
    audit(db, user, "rfi.create", f"RFI {r.number}", pid)
    db.commit()
    db.refresh(r)
    return rfi_out(r, _acts(db, pid), today())


@router.patch("/rfis/{rid}")
def update_rfi(pid: int, rid: int, body: RFIBody, user: User = Depends(require("rfis", "write")), db: Session = Depends(get_session)) -> dict:
    """Change an RFI (answer it, close it...). Closing fills in today's date; each change is audited."""
    load_project(db, user, pid)
    r = db.get(RFI, rid)
    if r is None or r.project_id != pid:
        raise HTTPException(404, "RFI not found.")
    changes = body.model_dump(exclude_unset=True)
    if changes.get("status") == "Closed" and not r.closed:
        r.closed = today()
        changes.setdefault("ball_in_court", "")
    if changes.get("status") == "Open":
        r.closed = None
    changed = apply_changes(r, changes, EDITABLE_RFI)
    db.add(r)
    audit(db, user, "rfi.update", f"RFI {r.number}", pid, changed)
    db.commit()
    db.refresh(r)
    return rfi_out(r, _acts(db, pid), today())
