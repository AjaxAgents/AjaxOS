"""Admin routes: integrations (connector status, test, sync), users & roles, company directory.

ELI5: the control room. Admins see whether each outside system is connected,
can press "Test" or "Sync now", and can change someone's role.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select

from ..connectors import CONNECTORS
from ..db import get_session
from ..models import AuditEvent, Company, Contact, Project, SyncRun, User
from ..registry import ROLES
from ..security import current_user, load_project, require
from .auth import user_out
from .common import audit

router = APIRouter(prefix="/api", tags=["admin"])


@router.get("/integrations")
def integrations(user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> list[dict]:
    out = []
    for key, c in CONNECTORS.items():
        runs = db.exec(select(SyncRun).where(SyncRun.connector == key).order_by(col(SyncRun.started_at).desc()).limit(5)).all()
        out.append({**c.status(), "recent_runs": [r.model_dump() for r in runs]})
    return out


@router.post("/integrations/{key}/test")
def test_integration(key: str, user: User = Depends(require("integrations", "admin"))) -> dict:
    c = CONNECTORS.get(key)
    if c is None:
        raise HTTPException(404, "Unknown connector.")
    res = c.test_connection()
    return {"ok": res.ok, "message": res.message}


@router.post("/integrations/{key}/sync/{pid}")
def sync_integration(key: str, pid: int, user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> dict:
    c = CONNECTORS.get(key)
    if c is None:
        raise HTTPException(404, "Unknown connector.")
    p = load_project(db, user, pid)
    run = c.run_sync(db, p)
    audit(db, user, "integration.sync", f"{key} {p.number}", pid, {"ok": run.ok, "message": run.message})
    db.commit()
    return run.model_dump()


@router.get("/users")
def users(user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    return {"users": [user_out(u) | {"is_active": u.is_active} for u in db.exec(select(User).order_by(User.name)).all()],
            "roles": [{"id": k, **v} for k, v in ROLES.items()]}


class RoleBody(BaseModel):
    role: str


@router.patch("/users/{uid}")
def set_role(uid: int, body: RoleBody, user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    target = db.get(User, uid)
    if target is None:
        raise HTTPException(404, "User not found.")
    if body.role not in ROLES:
        raise HTTPException(422, "Unknown role.")
    if target.id == user.id and body.role != "admin":
        raise HTTPException(422, "You can't remove your own admin role.")
    old, target.role = target.role, body.role
    db.add(target)
    audit(db, user, "user.role", target.email, None, {"from": old, "to": body.role})
    db.commit()
    return user_out(target)


@router.get("/audit")
def audit_log(user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> list[dict]:
    events = db.exec(select(AuditEvent).order_by(col(AuditEvent.at).desc()).limit(200)).all()
    names = {u.id: u.name for u in db.exec(select(User)).all()}
    numbers = {p.id: p.number for p in db.exec(select(Project)).all()}
    return [e.model_dump() | {"user": names.get(e.user_id, ""), "project": numbers.get(e.project_id, "")} for e in events]


@router.get("/companies")
def companies(user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    out = []
    for c in db.exec(select(Company).order_by(Company.name)).all():
        contacts = db.exec(select(Contact).where(Contact.company_id == c.id)).all()
        out.append(c.model_dump() | {"contacts": [ct.model_dump() for ct in contacts]})
    return out
