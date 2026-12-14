"""App-wide information: the tool list, roles, preferences, notifications and search.

ELI5: the website asks these routes "what tools can I see?", "what did I set up
last time?" (preferences), "anything new for me?" (notifications) and "find
anything called X" (search, the Ctrl+K box).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, or_, select

from .. import __version__
from ..config import settings
from ..connectors import CONNECTORS
from ..db import get_session
from ..models import RFI, Activity, Company, Notification, Preference, Project, Submittal, User, utcnow
from ..registry import CATEGORY_ORDER, allows, permission_matrix, tools_for
from ..security import current_user, require, visible_project_ids

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/meta/app")
def app_info(user: User = Depends(current_user)) -> dict:
    """Facts about this AjaxOS: its version, whether it's running on demo data, and how each connector is set up."""
    return {
        "version": __version__,
        "demo_mode": settings.demo_mode,
        "connectors": {k: c.mode for k, c in CONNECTORS.items()},
    }


@router.get("/meta/tools")
def tools(user: User = Depends(current_user)) -> dict:
    """The tools menu for this person: every tool with its group, status and what this person may do with it."""
    return {"categories": CATEGORY_ORDER, "tools": tools_for(user)}


@router.get("/meta/permissions")
def permissions(user: User = Depends(require("users", "read"))) -> dict:
    """The whole who-can-do-what grid (every role x every tool), for the Users & Permissions page."""
    return permission_matrix()


# --------------------------------------------------------------------------- preferences


class PrefBody(BaseModel):
    """A saved preference's value (any JSON: a layout, a column order, a theme...)."""
    value: object = None


@router.get("/prefs")
def get_prefs(user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Every preference this person has saved (layouts, columns, pins, theme), so the website can set itself up their way."""
    return {p.key: p.value for p in db.exec(select(Preference).where(Preference.user_id == user.id)).all()}


@router.put("/prefs/{key}")
def put_pref(key: str, body: PrefBody, user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Save one preference for this person."""
    if len(key) > 120:
        raise HTTPException(400, "Preference key too long.")
    pref = db.get(Preference, (user.id, key)) or Preference(user_id=user.id, key=key)
    pref.value, pref.updated_at = body.value, utcnow()
    db.add(pref)
    db.commit()
    return {"key": key, "value": pref.value}


@router.delete("/prefs/{key}")
def delete_pref(key: str, user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Forget one of this person's preferences (back to the default)."""
    pref = db.get(Preference, (user.id, key))
    if pref:
        db.delete(pref)
        db.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- notifications


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    """This person's 50 most recent notifications, newest first."""
    rows = db.exec(select(Notification).where(Notification.user_id == user.id).order_by(col(Notification.created_at).desc()).limit(50)).all()
    return [n.model_dump() for n in rows]


@router.post("/notifications/{nid}/read")
def mark_read(nid: int, user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Mark one of your notifications as read."""
    n = db.get(Notification, nid)
    if n and n.user_id == user.id:
        n.read = True
        db.add(n)
        db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Mark all of your notifications as read."""
    for n in db.exec(select(Notification).where(Notification.user_id == user.id, Notification.read == False)).all():  # noqa: E712
        n.read = True
        db.add(n)
    db.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- search (Ctrl+K)


@router.get("/search")
def search(q: str = "", user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    """Find projects, submittals, RFIs, activities and companies by number or words, across the user's projects."""
    q = q.strip()
    if len(q) < 2:
        return {"query": q, "results": []}
    like = f"%{q}%"
    pids = visible_project_ids(db, user)
    projects = {p.id: p for p in db.exec(select(Project).where(col(Project.id).in_(pids))).all()}
    results: list[dict] = []

    for p in projects.values():
        if q.lower() in f"{p.number} {p.name} {p.city} {p.client}".lower():
            results.append({"kind": "project", "title": f"{p.number} {p.name}", "subtitle": f"{p.city}, {p.state} · {p.stage}",
                            "link": f"#/p/{p.id}/home"})

    if allows(user.role, "submittals"):
        for s in db.exec(select(Submittal).where(col(Submittal.project_id).in_(pids),
                                                 or_(col(Submittal.title).ilike(like), col(Submittal.number).ilike(like),
                                                     col(Submittal.spec_section).ilike(like))).limit(8)).all():
            results.append({"kind": "submittal", "title": f"{s.number} {s.title}", "subtitle": f"{projects[s.project_id].number} · {s.status}",
                            "link": f"#/p/{s.project_id}/submittals?open={s.id}"})
    if allows(user.role, "rfis"):
        rfi_filter = [col(RFI.subject).ilike(like)]
        if q.isdigit():
            rfi_filter.append(RFI.number == int(q))
        for r in db.exec(select(RFI).where(col(RFI.project_id).in_(pids), or_(*rfi_filter)).limit(8)).all():
            results.append({"kind": "rfi", "title": f"RFI {r.number:03d} {r.subject}", "subtitle": f"{projects[r.project_id].number} · {r.status}",
                            "link": f"#/p/{r.project_id}/rfis?open={r.id}"})
    if allows(user.role, "schedule"):
        for a in db.exec(select(Activity).where(col(Activity.project_id).in_(pids),
                                                or_(col(Activity.name).ilike(like), col(Activity.code).ilike(like))).limit(8)).all():
            results.append({"kind": "activity", "title": f"{a.code} {a.name}", "subtitle": f"{projects[a.project_id].number} · {a.wbs}",
                            "link": f"#/p/{a.project_id}/schedule?open={a.id}"})
    for c in db.exec(select(Company).where(or_(col(Company.name).ilike(like), col(Company.trade).ilike(like))).limit(6)).all():
        results.append({"kind": "company", "title": c.name, "subtitle": c.trade, "link": f"#/c/company_directory?open={c.id}"})
    return {"query": q, "results": results[:30]}
