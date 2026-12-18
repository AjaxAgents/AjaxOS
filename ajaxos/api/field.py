"""Field routes: Daily Logs, Deliveries and Inspections - the superintendent's day.

ELI5:
- Daily Log: one page per day. Manpower, weather and notes are typed in; the
  day's deliveries, inspections and the schedule work in progress are filled in
  AUTOMATICALLY from the other tools, so nobody types the same thing twice.
- Deliveries: booking a truck runs the Granted rules (services/deliveries.py) and
  the booking is approved, sent for review, or rejected with the reasons.
- Inspections: requests to the building department, with a one-click link to
  that department's own scheduling portal.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import AHJ, Activity, DailyLog, Delivery, Inspection, ManpowerEntry, User, utcnow
from ..security import current_user, load_project, require
from ..services.deliveries import Booking, SiteRules, evaluate
from .common import apply_changes, audit, row, today

router = APIRouter(prefix="/api", tags=["field"])

# --------------------------------------------------------------------------- daily logs


@router.get("/projects/{pid}/daily-logs")
def list_logs(pid: int, start: Optional[date] = None, end: Optional[date] = None, user: User = Depends(require("daily_log")),
              db: Session = Depends(get_session)) -> list[dict]:
    """A calendar's worth of days: which have a log, its status and headcount."""
    load_project(db, user, pid)
    end = end or today()
    start = start or end - timedelta(days=41)
    logs = db.exec(select(DailyLog).where(DailyLog.project_id == pid, DailyLog.log_date >= start, DailyLog.log_date <= end)).all()
    out = []
    for lg in logs:
        crew = db.exec(select(ManpowerEntry).where(ManpowerEntry.log_id == lg.id)).all()
        out.append({"date": lg.log_date, "status": lg.status, "workers": sum(c.workers for c in crew),
                    "weather": lg.weather, "created_by": lg.created_by})
    return sorted(out, key=lambda x: x["date"])


@router.get("/projects/{pid}/daily-logs/{day}")
def get_log(pid: int, day: date, user: User = Depends(require("daily_log")), db: Session = Depends(get_session)) -> dict:
    """One day's daily log for a project, with the deliveries, inspections and scheduled work for that day pulled in
    automatically."""
    load_project(db, user, pid)
    lg = db.exec(select(DailyLog).where(DailyLog.project_id == pid, DailyLog.log_date == day)).first()
    crew = db.exec(select(ManpowerEntry).where(ManpowerEntry.log_id == lg.id)).all() if lg else []
    # Pulled in automatically from the other tools:
    deliveries = db.exec(select(Delivery).where(Delivery.project_id == pid, Delivery.delivery_date == day)
                         .order_by(Delivery.slot_start)).all()
    inspections = db.exec(select(Inspection).where(Inspection.project_id == pid, Inspection.scheduled_date == day)).all()
    working = db.exec(select(Activity).where(Activity.project_id == pid, Activity.is_milestone == False,  # noqa: E712
                                             col(Activity.actual_start) <= day)).all()
    working = [a for a in working if a.actual_finish is None or a.actual_finish >= day]
    return {
        "date": day,
        "log": lg.model_dump() if lg else None,
        "manpower": [c.model_dump() for c in crew],
        "deliveries": [d.model_dump() for d in deliveries],
        "inspections": [i.model_dump() for i in inspections],
        "activities": [{"id": a.id, "code": a.code, "name": a.name, "responsible": a.responsible, "pct": a.pct_complete,
                        "finished_today": a.actual_finish == day} for a in working],
    }


class CrewRow(BaseModel):
    """One line of the manpower table: which company, trade, how many workers, how many hours, where."""
    company: str
    trade: str = ""
    workers: int = Field(ge=0, le=2000)
    hours: float = Field(ge=0, le=24)
    location: str = ""
    notes: str = ""


class LogBody(BaseModel):
    """What saving a daily log sends: weather, notes, safety notes, delays, status and the manpower rows."""
    weather: Optional[dict] = None
    notes: str = ""
    safety_notes: str = ""
    delays: str = ""
    status: str = "Draft"
    manpower: list[CrewRow] = []


@router.put("/projects/{pid}/daily-logs/{day}")
def save_log(pid: int, day: date, body: LogBody, user: User = Depends(require("daily_log", "write")),
             db: Session = Depends(get_session)) -> dict:
    """Create or replace the log for one day (manpower rows are replaced as a set)."""
    p = load_project(db, user, pid)
    if day > today():
        raise HTTPException(422, "You can't log a day that hasn't happened yet.")
    if body.status not in ("Draft", "Submitted"):
        raise HTTPException(422, "Status must be Draft or Submitted.")
    lg = db.exec(select(DailyLog).where(DailyLog.project_id == pid, DailyLog.log_date == day)).first()
    if lg is None:
        lg = DailyLog(project_id=pid, log_date=day, created_by=user.name, source="ajaxos")
    lg.weather = body.weather if body.weather is not None else lg.weather
    lg.notes, lg.safety_notes, lg.delays, lg.status, lg.updated_at = body.notes, body.safety_notes, body.delays, body.status, utcnow()
    db.add(lg)
    db.flush()
    for old in db.exec(select(ManpowerEntry).where(ManpowerEntry.log_id == lg.id)).all():
        db.delete(old)
    for c in body.manpower:
        if c.company.strip():
            db.add(ManpowerEntry(log_id=lg.id, **c.model_dump()))
    audit(db, user, "daily_log.save", f"{p.number} {day}", pid, {"status": body.status, "crews": len(body.manpower)})
    db.commit()
    return get_log(pid, day, user, db)


# --------------------------------------------------------------------------- deliveries

RULES = SiteRules()  # per-project settings come later (Granted's Project Settings page)
ZONES = ["Laydown A", "Laydown B", "Hoist - North", "Roof (crane)"]


def _lookahead(db: Session, pid: int) -> dict[int, dict]:
    """The unfinished activities starting in the next six weeks - the work a delivery can be tied to (rule R05 needs
    this)."""
    d = today()
    acts = db.exec(select(Activity).where(Activity.project_id == pid, Activity.is_milestone == False, Activity.actual_finish == None)).all()  # noqa: E711,E712
    return {a.id: {"code": a.code, "name": a.name, "start": a.actual_start or a.early_start, "finish": a.early_finish,
                   "responsible": a.responsible, "trade": a.trade}
            for a in acts if a.early_start and a.early_start <= d + timedelta(days=42)}


@router.get("/projects/{pid}/deliveries")
def list_deliveries(pid: int, start: Optional[date] = None, end: Optional[date] = None, user: User = Depends(require("deliveries")),
                    db: Session = Depends(get_session)) -> dict:
    """Deliveries booked between two dates (by default last week to two weeks out), each with the activity it feeds."""
    load_project(db, user, pid)
    start = start or today() - timedelta(days=7)
    end = end or today() + timedelta(days=14)
    rows = db.exec(select(Delivery).where(Delivery.project_id == pid, Delivery.delivery_date >= start, Delivery.delivery_date <= end)
                   .order_by(Delivery.delivery_date, Delivery.slot_start)).all()
    look = _lookahead(db, pid)
    acts = {a.id: a for a in db.exec(select(Activity).where(Activity.project_id == pid)).all()}
    return {
        "rules": {"gate_open": RULES.gate_open, "gate_close": RULES.gate_close, "trucks_per_slot": RULES.trucks_per_slot,
                  "min_notice_hours": RULES.min_notice_hours, "max_pallets": RULES.max_pallets, "work_days": RULES.work_days},
        "gates": list(RULES.trucks_per_slot), "zones": ZONES,
        "deliveries": [row(d, activity_code=acts[d.activity_id].code if d.activity_id in acts else None,
                           activity_name=acts[d.activity_id].name if d.activity_id in acts else None) for d in rows],
        "lookahead": [{"id": k, **v} for k, v in sorted(look.items(), key=lambda kv: kv[1]["start"])],
    }


class DeliveryBody(BaseModel):
    """What a delivery booking sends: company, material, gate, date, time slot, pallets, site contact and the activity
    it's for."""
    company: str = ""
    material: str = ""
    gate: str = "Gate 1"
    zone: str = ""
    delivery_date: date
    slot_start: str = "07:00"
    pallets: int = 0
    contact_name: str = ""
    contact_phone: str = ""
    activity_id: Optional[int] = None
    early_reason: str = ""
    notes: str = ""


def _check(db: Session, pid: int, body: DeliveryBody, ignore_id: int | None = None) -> dict:
    """Run the Granted delivery rules (services/deliveries.py) on a booking against every other booking and the look-
    ahead, and say approve / review / reject and why."""
    existing = [{"gate": d.gate, "delivery_date": d.delivery_date, "slot_start": d.slot_start, "company": d.company,
                 "activity_id": d.activity_id, "status": d.status}
                for d in db.exec(select(Delivery).where(Delivery.project_id == pid)).all() if d.id != ignore_id]
    b = Booking(company=body.company, material=body.material, gate=body.gate, delivery_date=body.delivery_date,
                slot_start=body.slot_start, pallets=body.pallets, contact_name=body.contact_name,
                contact_phone=body.contact_phone, activity_id=body.activity_id, early_reason=body.early_reason)
    return evaluate(b, RULES, existing, _lookahead(db, pid), datetime.now())


@router.post("/projects/{pid}/deliveries/check")
def check_delivery(pid: int, body: DeliveryBody, user: User = Depends(require("deliveries")), db: Session = Depends(get_session)) -> dict:
    """Dry run: what WOULD happen if this were booked? (The form calls this as you type.)"""
    load_project(db, user, pid)
    return _check(db, pid, body)


@router.post("/projects/{pid}/deliveries")
def book_delivery(pid: int, body: DeliveryBody, user: User = Depends(require("deliveries", "write")),
                  db: Session = Depends(get_session)) -> dict:
    """Book a delivery: run the delivery rules first, save it with their verdict as its status, and note it in the audit
    trail."""
    load_project(db, user, pid)
    result = _check(db, pid, body)
    h = int(body.slot_start[:2])
    d = Delivery(project_id=pid, company=body.company, material=body.material, gate=body.gate, zone=body.zone,
                 delivery_date=body.delivery_date, slot_start=body.slot_start, slot_end=f"{h + 1:02d}:{body.slot_start[3:]}",
                 pallets=body.pallets, contact_name=body.contact_name, contact_phone=body.contact_phone,
                 activity_id=body.activity_id, notes=body.notes or body.early_reason, status=result["outcome"],
                 flags=[c for c in result["checks"] if not c["ok"]], source="ajaxos")
    db.add(d)
    db.flush()
    audit(db, user, "delivery.book", f"{d.material} {d.delivery_date}", pid, {"outcome": result["outcome"]})
    db.commit()
    db.refresh(d)
    return {"delivery": d.model_dump(), **result}


class DeliveryStatusBody(BaseModel):
    """The new status for a delivery (Approved, Rejected, Arrived, No-show...)."""
    status: str


@router.patch("/projects/{pid}/deliveries/{did}")
def set_delivery_status(pid: int, did: int, body: DeliveryStatusBody, user: User = Depends(require("deliveries", "write")),
                        db: Session = Depends(get_session)) -> dict:
    """Change a delivery's status (approve it, mark it arrived...). Only known statuses are accepted, and the change is
    audited."""
    load_project(db, user, pid)
    d = db.get(Delivery, did)
    if d is None or d.project_id != pid:
        raise HTTPException(404, "Delivery not found.")
    if body.status not in ("Approved", "Rejected", "Cancelled", "Arrived", "No-show", "Needs review"):
        raise HTTPException(422, "Unknown status.")
    old, d.status = d.status, body.status
    db.add(d)
    audit(db, user, "delivery.status", f"{d.material} {d.delivery_date}", pid, {"from": old, "to": body.status})
    db.commit()
    return d.model_dump()


# --------------------------------------------------------------------------- inspections & AHJ portals


@router.get("/ahj")
def list_ahj(user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    """Every building department (AHJ) with its inspection-scheduling portal link."""
    return [a.model_dump() for a in db.exec(select(AHJ).order_by(AHJ.name)).all()]


class AHJBody(BaseModel):
    """What editing an AHJ sends: name, jurisdiction, portal link, phone and notes."""
    name: Optional[str] = None
    jurisdiction: Optional[str] = None
    portal_url: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None


@router.post("/ahj")
def add_ahj(body: AHJBody, user: User = Depends(require("inspections", "write")), db: Session = Depends(get_session)) -> dict:
    """Add a building department and its inspection portal. Links must be https:// (same rule as editing)."""
    if not (body.name or "").strip():
        raise HTTPException(422, "Give the building department's name.")
    if body.portal_url and not body.portal_url.startswith("https://"):
        raise HTTPException(422, "Portal links must start with https://")
    a = AHJ(**{k: (v or "").strip() for k, v in body.model_dump().items()})
    db.add(a)
    audit(db, user, "ahj.create", a.name)
    db.commit()
    db.refresh(a)
    return a.model_dump()


@router.patch("/ahj/{aid}")
def update_ahj(aid: int, body: AHJBody, user: User = Depends(require("inspections", "write")), db: Session = Depends(get_session)) -> dict:
    """Edit a building department's details. Portal links must be https:// so nobody can slip in a bad link."""
    a = db.get(AHJ, aid)
    if a is None:
        raise HTTPException(404, "Not found.")
    if body.portal_url and not body.portal_url.startswith("https://"):
        raise HTTPException(422, "Portal links must start with https://")
    changed = apply_changes(a, body.model_dump(exclude_unset=True), set(AHJBody.model_fields))
    db.add(a)
    audit(db, user, "ahj.update", a.name, None, changed)
    db.commit()
    return a.model_dump()


@router.get("/projects/{pid}/inspections")
def list_inspections(pid: int, user: User = Depends(require("inspections")), db: Session = Depends(get_session)) -> dict:
    """A project's inspections, each with the activity it holds up and the building department's portal link."""
    load_project(db, user, pid)
    acts = {a.id: a for a in db.exec(select(Activity).where(Activity.project_id == pid)).all()}
    ahjs = {a.id: a for a in db.exec(select(AHJ)).all()}
    rows = db.exec(select(Inspection).where(Inspection.project_id == pid)).all()
    out = []
    for i in rows:
        a = acts.get(i.activity_id)
        out.append(row(i, activity_code=a.code if a else None, activity_name=a.name if a else None,
                       ahj_name=ahjs[i.ahj_id].name if i.ahj_id in ahjs else "", portal_url=ahjs[i.ahj_id].portal_url if i.ahj_id in ahjs else ""))
    out.sort(key=lambda x: (x["scheduled_date"] or date.max), reverse=False)
    project_ahj = next((a.model_dump() for a in ahjs.values() if any(i.ahj_id == a.id for i in rows)), None)
    return {"inspections": out, "ahj": project_ahj}


class InspectionBody(BaseModel):
    """What creating or editing an inspection sends: type, discipline, location, permit, dates, status, inspector, result."""
    inspection_type: Optional[str] = None
    discipline: Optional[str] = None
    location: Optional[str] = None
    permit_number: Optional[str] = None
    requested_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    time_window: Optional[str] = None
    status: Optional[str] = None
    inspector: Optional[str] = None
    result_notes: Optional[str] = None
    confirmation: Optional[str] = None
    activity_id: Optional[int] = None
    ahj_id: Optional[int] = None


EDITABLE_INS = set(InspectionBody.model_fields)


@router.post("/projects/{pid}/inspections")
def create_inspection(pid: int, body: InspectionBody, user: User = Depends(require("inspections", "write")),
                      db: Session = Depends(get_session)) -> dict:
    """Add an inspection to a project. If no building department is picked, it reuses the one this job already uses."""
    load_project(db, user, pid)
    if not body.inspection_type:
        raise HTTPException(422, "Say what is being inspected.")
    i = Inspection(project_id=pid, inspection_type=body.inspection_type, status="Draft", source="ajaxos")
    apply_changes(i, body.model_dump(exclude_unset=True, exclude={"inspection_type"}), EDITABLE_INS)
    if i.ahj_id is None:  # default to the AHJ already used on this job
        prev = db.exec(select(Inspection).where(Inspection.project_id == pid, Inspection.ahj_id != None)).first()  # noqa: E711
        if prev:
            i.ahj_id, i.permit_number = prev.ahj_id, i.permit_number or prev.permit_number
    db.add(i)
    db.flush()
    audit(db, user, "inspection.create", i.inspection_type, pid)
    db.commit()
    db.refresh(i)
    return i.model_dump()


@router.patch("/projects/{pid}/inspections/{iid}")
def update_inspection(pid: int, iid: int, body: InspectionBody, user: User = Depends(require("inspections", "write")),
                      db: Session = Depends(get_session)) -> dict:
    """Change an inspection (request it, schedule it, record the result). Fills in today's date when it is first marked
    Requested."""
    load_project(db, user, pid)
    i = db.get(Inspection, iid)
    if i is None or i.project_id != pid:
        raise HTTPException(404, "Inspection not found.")
    changes = body.model_dump(exclude_unset=True)
    if changes.get("status") == "Requested" and not i.requested_date:
        changes.setdefault("requested_date", today())
    changed = apply_changes(i, changes, EDITABLE_INS)
    db.add(i)
    audit(db, user, "inspection.update", i.inspection_type, pid, changed)
    db.commit()
    db.refresh(i)
    return i.model_dump()
