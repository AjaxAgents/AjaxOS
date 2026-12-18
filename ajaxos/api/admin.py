"""Admin routes: integrations (connector status, test, sync), users & roles, company directory.

ELI5: the control room. Admins see whether each outside system is connected,
can press "Test" or "Sync now", add people, give someone a new one-time setup
code (to choose or reset their password), and change someone's role.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select

from ..config import settings
from ..connectors import CONNECTORS
from ..db import get_session
from ..models import AuditEvent, Company, Contact, Project, SyncRun, User
from ..registry import ROLES, email_domain, gate_open
from ..security import current_user, load_project, require
from ..services.accounts import issue_setup_code, setup_pending
from .auth import user_out
from .common import audit

router = APIRouter(prefix="/api", tags=["admin"])


@router.get("/integrations")
def integrations(user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> list[dict]:
    """List every outside-system connection (Procore, P6, Outbuild, CMiC) with its status and its last five sync runs.
    Admins only."""
    out = []
    for key, c in CONNECTORS.items():
        runs = db.exec(select(SyncRun).where(SyncRun.connector == key).order_by(col(SyncRun.started_at).desc()).limit(5)).all()
        out.append({**c.status(), "recent_runs": [r.model_dump() for r in runs]})
    return out


@router.post("/integrations/{key}/test")
def test_integration(key: str, user: User = Depends(require("integrations", "admin"))) -> dict:
    """Ask one connector to check it can reach its system (a harmless 'are you there?'), without copying any data."""
    c = CONNECTORS.get(key)
    if c is None:
        raise HTTPException(404, "Unknown connector.")
    res = c.test_connection()
    return {"ok": res.ok, "message": res.message}


@router.post("/integrations/{key}/sync/{pid}")
def sync_integration(key: str, pid: int, user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> dict:
    """Pull the latest data from one connector into one project now, and note it in the audit trail."""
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
    """Everyone who can sign in, what role they have and whether they can see CMiC data, plus the list of roles to choose
    from."""
    return {"users": [_admin_view(u) for u in db.exec(select(User).order_by(User.name)).all()],
            "roles": [{"id": k, **v} for k, v in ROLES.items()], "cmic_domains": list(settings.cmic_email_domains)}


def _admin_view(u: User) -> dict:
    """A user as the Users page shows them: whether they can see CMiC data right now, and whether they have chosen a
    password yet or still hold an unused setup code."""
    return user_out(u) | {"is_active": u.is_active, "cmic_access": u.cmic_access or "auto", "cmic_ok": gate_open(u, "cmic"),
                          "password_set": bool(u.password_hash), "setup_pending": setup_pending(u),
                          "setup_expires_at": u.setup_expires_at if setup_pending(u) else None}


class NewPerson(BaseModel):
    """Who an admin is adding: their name, work email, job title and role."""
    name: str
    email: str
    title: str = ""
    role: str = "viewer"


@router.post("/users")
def add_user(body: NewPerson, user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    """Add a person. They get no password: the answer carries a one-time setup code (shown to the admin once, never
    stored) that the person uses on the sign-in page to choose their own. Audited."""
    email, name = body.email.strip().lower(), " ".join(body.name.split())
    if not email_domain(email) or "." not in email_domain(email) or " " in email or len(email) > 254:
        raise HTTPException(422, "That doesn't look like an email address.")
    if not name or len(name) > 120:
        raise HTTPException(422, "Give the person's name.")
    if body.role not in ROLES:
        raise HTTPException(422, "Unknown role.")
    if db.exec(select(User).where(User.email == email)).first():
        raise HTTPException(409, "Someone with that email is already here.")
    person = User(email=email, name=name, title=body.title.strip()[:120], role=body.role, password_hash="")
    db.add(person)
    db.flush()
    code = issue_setup_code(db, person)
    audit(db, user, "user.add", email, None, {"role": body.role})
    db.commit()
    return {"user": _admin_view(person), "setup_code": code}


@router.post("/users/{uid}/setup-code")
def new_setup_code(uid: int, user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    """Give someone a fresh one-time setup code, e.g. when they forgot their password. Their old password stops
    working and they're signed out everywhere (rule ACC-5). Not for yourself, so an admin can't lock themselves out."""
    target = db.get(User, uid)
    if target is None:
        raise HTTPException(404, "User not found.")
    if target.id == user.id:
        raise HTTPException(422, "You can't reset your own sign-in. Ask another admin.")
    code = issue_setup_code(db, target)
    audit(db, user, "user.setup_code", target.email)
    db.commit()
    return {"user": _admin_view(target), "setup_code": code}


class UserChange(BaseModel):
    """What an admin may change about a person: their role, and their CMiC access (auto = by email, always, or never)."""
    role: Optional[str] = None
    cmic_access: Optional[str] = None  # auto, always or never


@router.patch("/users/{uid}")
def change_user(uid: int, body: UserChange, user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> dict:
    """Change someone's role and/or whether they may see CMiC data. Every change is audited."""
    target = db.get(User, uid)
    if target is None:
        raise HTTPException(404, "User not found.")
    if body.role is not None:
        if body.role not in ROLES:
            raise HTTPException(422, "Unknown role.")
        if target.id == user.id and body.role != "admin":
            raise HTTPException(422, "You can't remove your own admin role.")
        old, target.role = target.role, body.role
        audit(db, user, "user.role", target.email, None, {"from": old, "to": body.role})
    if body.cmic_access is not None:
        if body.cmic_access not in ("auto", "always", "never"):
            raise HTTPException(422, "CMiC access must be auto, always or never.")
        old, target.cmic_access = target.cmic_access or "auto", body.cmic_access
        audit(db, user, "user.cmic_access", target.email, None, {"from": old, "to": body.cmic_access})
    db.add(target)
    db.commit()
    return _admin_view(target)


@router.get("/audit")
def audit_log(user: User = Depends(require("users", "admin")), db: Session = Depends(get_session)) -> list[dict]:
    """The last 200 things people changed, newest first, with names and project numbers filled in. Admins only."""
    events = db.exec(select(AuditEvent).order_by(col(AuditEvent.at).desc()).limit(200)).all()
    names = {u.id: u.name for u in db.exec(select(User)).all()}
    numbers = {p.id: p.number for p in db.exec(select(Project)).all()}
    return [e.model_dump() | {"user": names.get(e.user_id, ""), "project": numbers.get(e.project_id, "")} for e in events]


@router.get("/companies")
def companies(user: User = Depends(current_user), db: Session = Depends(get_session)) -> list[dict]:
    """Every company in the directory (subcontractors, suppliers, designers) with its contacts."""
    out = []
    for c in db.exec(select(Company).order_by(Company.name)).all():
        contacts = db.exec(select(Contact).where(Contact.company_id == c.id)).all()
        out.append(c.model_dump() | {"contacts": [ct.model_dump() for ct in contacts]})
    return out
