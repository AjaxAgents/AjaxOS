"""Projects: the portfolio list, one project's details, its team, and its activity feed.

ELI5: `/api/projects` is the list of jobs you're allowed to see, each with a few
health numbers so the Portfolio page can colour-code them. `/api/projects/{id}`
is one job's "about" card. Projects normally arrive from Procore or CMiC; until those
are connected, an admin can add one by hand (number, name, place) so the tools that
run on AjaxOS's own records and lists can be used on it.
"""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import RFI, Activity, Company, Contact, DailyLog, Delivery, Inspection, Project, ProjectMember, Submittal, User
from ..registry import allows
from ..security import current_user, load_project, require, visible_project_ids
from ..services import status_report as sr
from .common import audit, row, today

router = APIRouter(prefix="/api/projects", tags=["projects"])


MONEY_FIELDS = ("cost_to_date", "projected_cost", "revised_budget", "projected_variance", "underbilled")


def project_card(db: Session, p: Project, d: date, user: User | None = None) -> dict:
    """A project plus the headline numbers the Portfolio and project switcher show.

    Job-cost figures are blanked for roles that can't open Budget (contract value stays: it's public to the team).
    """
    sched = sr.schedule_summary(db, p, d)
    fin = sr.financial_summary(db, p, d)
    subs = sr.submittal_summary(db, p, d)
    rfis = sr.rfi_summary(db, p, d)
    health = sr.health(sched, fin)
    if user is not None and not allows(user.role, "budget"):
        health = {**health, "reasons": [r for r in health["reasons"] if "$" not in r]}
        if not health["reasons"] and health["status"] != "On track" and (sched.get("variance_days") or 0) <= 0:
            health = {"status": "On track", "reasons": []}  # don't hint at money through the colour either
    card = row(
        p,
        health=health,
        pct_complete=sched.get("pct_complete", 0),
        planned_pct=sched.get("planned_pct", 0),
        forecast_finish=sched.get("forecast_finish"),
        variance_days=sched.get("variance_days"),
        cost_to_date=fin["cost_to_date"],
        projected_cost=fin["projected_cost"],
        revised_budget=fin["revised_budget"],
        projected_variance=fin["projected_variance"],
        underbilled=fin["billing"]["figures"]["E1"]["value"] if fin["billing"] else None,
        open_rfis=rfis["open"],
        overdue_rfis=rfis["overdue"],
        open_submittals=subs["open"] + subs["with_design"],
        submittals_at_risk=len(subs["at_risk"]),
    )
    if user is not None and not allows(user.role, "budget"):
        for k in MONEY_FIELDS:
            card[k] = None
    return card


@router.get("")
def list_projects(user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    """The projects this person can see (their team's, or all for company-wide roles), each as a summary card."""
    ids = visible_project_ids(db, user)
    projects = db.exec(select(Project).where(col(Project.id).in_(ids)).order_by(Project.number)).all()
    d = today()
    return [project_card(db, p, d, user) for p in projects]


@router.get("/{pid}")
def get_project(pid: int, user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """One project's summary card, if this person is on its team."""
    p = load_project(db, user, pid)
    return project_card(db, p, today(), user)


@router.get("/{pid}/directory")
def directory(pid: int, user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Everyone on the job: the Ajax team, plus every company that owns schedule activities, with contacts."""
    p = load_project(db, user, pid)
    names = set(db.exec(select(Activity.responsible).where(Activity.project_id == pid)).all())
    companies = db.exec(select(Company).where(or_names(names))).all()
    design = db.exec(select(Company).where(col(Company.kind).in_(["architect", "engineer"]))).all()
    out = []
    for c in sorted({c.id: c for c in [*companies, *design]}.values(), key=lambda c: (c.kind != "ajax", c.trade)):
        contacts = db.exec(select(Contact).where(Contact.company_id == c.id)).all()
        out.append(row(c, contacts=[ct.model_dump() for ct in contacts]))
    team = [{"role": "Project Executive", "name": p.project_executive}, {"role": "Project Manager", "name": p.project_manager},
            {"role": "Superintendent", "name": p.superintendent}, {"role": "Scheduler", "name": p.scheduler}]
    return {"team": team, "companies": out, "client": p.client}


def or_names(names: set[str]):
    """A database filter for 'company name is one of these'."""
    return col(Company.name).in_(list(names))


@router.get("/{pid}/feed")
def feed(pid: int, user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    """Recent happenings on the job, newest first, built from the records themselves."""
    load_project(db, user, pid)
    d = today()
    since = d - timedelta(days=10)
    items: list[dict] = []
    for r in db.exec(select(RFI).where(RFI.project_id == pid, RFI.created >= since)).all():
        items.append({"date": r.created, "kind": "rfi", "text": f"RFI {r.number:03d} opened: {r.subject}", "link": f"#/p/{pid}/rfis?open={r.id}"})
    for r in db.exec(select(RFI).where(RFI.project_id == pid, RFI.closed >= since)).all():
        items.append({"date": r.closed, "kind": "rfi", "text": f"RFI {r.number:03d} answered", "link": f"#/p/{pid}/rfis?open={r.id}"})
    for s in db.exec(select(Submittal).where(Submittal.project_id == pid, Submittal.returned >= since)).all():
        items.append({"date": s.returned, "kind": "submittal", "text": f"{s.number} returned {s.status}", "link": f"#/p/{pid}/submittals?open={s.id}"})
    for s in db.exec(select(Submittal).where(Submittal.project_id == pid, Submittal.sent_to_design >= since)).all():
        items.append({"date": s.sent_to_design, "kind": "submittal", "text": f"{s.number} sent to design team", "link": f"#/p/{pid}/submittals?open={s.id}"})
    for lg in db.exec(select(DailyLog).where(DailyLog.project_id == pid, DailyLog.log_date >= since, DailyLog.status == "Submitted")).all():
        items.append({"date": lg.log_date, "kind": "daily_log", "text": f"Daily log submitted by {lg.created_by}", "link": f"#/p/{pid}/daily_log?date={lg.log_date}"})
    for i in db.exec(select(Inspection).where(Inspection.project_id == pid, Inspection.scheduled_date >= since,
                                              Inspection.scheduled_date <= d, col(Inspection.status).in_(["Passed", "Failed", "Partial"]))).all():
        items.append({"date": i.scheduled_date, "kind": "inspection", "text": f"{i.inspection_type}: {i.status}", "link": f"#/p/{pid}/inspections"})
    for a in db.exec(select(Activity).where(Activity.project_id == pid, Activity.actual_finish >= since)).all():
        items.append({"date": a.actual_finish, "kind": "schedule", "text": f"{a.code} {a.name} finished", "link": f"#/p/{pid}/schedule?open={a.id}"})
    arrived = db.exec(select(Delivery).where(Delivery.project_id == pid, Delivery.delivery_date >= d - timedelta(days=2),
                                             Delivery.delivery_date <= d, Delivery.status == "Arrived")).all()
    for dv in arrived[:6]:
        items.append({"date": dv.delivery_date, "kind": "delivery", "text": f"{dv.material} arrived ({dv.company})", "link": f"#/p/{pid}/deliveries"})
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:40]


STAGES = ("Preconstruction", "Construction", "Closeout", "Warranty")


class NewProject(BaseModel):
    """A project an admin adds by hand: the Ajax job number, its name, client, place and stage."""
    number: str = Field(max_length=40)
    name: str = Field(max_length=160)
    client: str = Field(default="", max_length=160)
    city: str = Field(default="", max_length=80)
    state: str = Field(default="", max_length=40)
    stage: str = "Construction"


@router.post("")
def add_project(body: NewProject, user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    """Add a project by hand (admins only - the same lock as Users & Permissions). Use the real Ajax job number (it must
    be new): it's what matches the job to the same one in Procore, P6 and CMiC once they're connected. Audited."""
    number, name = body.number.strip(), " ".join(body.name.split())
    if not number or not name:
        raise HTTPException(422, "Give the job number and the project name.")
    if body.stage not in STAGES:
        raise HTTPException(422, f"Stage must be one of: {', '.join(STAGES)}.")
    if db.exec(select(Project).where(Project.number == number)).first():
        raise HTTPException(409, f"Project {number} is already here.")
    p = Project(number=number, name=name, client=body.client.strip(), city=body.city.strip(), state=body.state.strip(),
                stage=body.stage, source="ajaxos")
    db.add(p)
    db.flush()
    db.add(ProjectMember(project_id=p.id, user_id=user.id))
    audit(db, user, "project.create", f"{number} {name}", p.id)
    db.commit()
    db.refresh(p)
    return project_card(db, p, today(), user)
