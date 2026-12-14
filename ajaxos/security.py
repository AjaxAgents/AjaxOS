"""Sign-in and permissions.

ELI5:
- Passwords are never stored. We store a "scrypt hash" instead: a one-way scramble
  that lets us check a password is right without being able to read it back.
  (Same scheme the Ajax Submittal Manager uses.)
- When you sign in we make a long random "token", keep it in the database, and put
  it in a browser cookie. Every later request shows the cookie; if the token is in
  our table and not expired, we know who you are.
- `require(tool, level)` is a guard you put on an API route: "only people who may
  WRITE to Submittals get past this point".
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session, select

from .config import settings
from .db import get_session
from .models import LoginSession, Project, ProjectMember, User, utcnow
from .registry import allows, user_allows

COOKIE_NAME = "ajaxos_session"


# --------------------------------------------------------------------------- passwords


def hash_password(password: str) -> str:
    """Scramble a password with a random salt. The result is safe to store."""
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    """True when `password` scrambles to the same value we stored. Never raises."""
    try:
        _, n, r, p, salt_b64, dk_b64 = stored.split("$")
        dk = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(dk, base64.b64decode(dk_b64))
    except Exception:
        return False


# --------------------------------------------------------------------------- sessions


def start_session(db: Session, user: User) -> LoginSession:
    """Create a new login for `user` and return it (the caller sets the cookie)."""
    sess = LoginSession(
        token=secrets.token_urlsafe(32),
        user_id=user.id,
        expires_at=utcnow() + timedelta(hours=settings.session_hours),
    )
    db.add(sess)
    db.commit()
    return sess


def end_session(db: Session, token: str | None) -> None:
    """Sign a browser out by deleting its token."""
    if not token:
        return
    sess = db.get(LoginSession, token)
    if sess:
        db.delete(sess)
        db.commit()


def current_user(request: Request, db: Session = Depends(get_session)) -> User:
    """FastAPI dependency: who is making this request? Answers 401 if nobody is signed in."""
    token = request.cookies.get(COOKIE_NAME)
    sess = db.get(LoginSession, token) if token else None
    if sess is None or sess.expires_at < utcnow():
        raise HTTPException(status_code=401, detail="Please sign in.")
    user = db.get(User, sess.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return user


def require(tool_id: str, level: str = "read"):
    """Build a guard: the request continues only if the user's role allows `level` on `tool_id`
    and they pass the tool's extra lock, if it has one (registry.gate_open: CMiC data needs a company email).

    Usage on a route:  user: User = Depends(require("submittals", "write"))
    """

    def guard(user: User = Depends(current_user)) -> User:
        """The check FastAPI runs before the route: is this person's role allowed this level on this tool, and are they
        past the tool's extra lock? If not, a clear 403 saying which."""
        if not user_allows(user, tool_id, level):
            if allows(user.role, tool_id, level):  # the role is fine; the tool's extra lock isn't
                raise HTTPException(status_code=403, detail="CMiC data is only for people signed in with an Ajax company email.")
            raise HTTPException(status_code=403, detail="Your role does not have access to this tool.")
        return user

    return guard


# --------------------------------------------------------------------------- project visibility


def sees_all_projects(user: User) -> bool:
    """Admins and executives see the whole portfolio; everyone else sees their own teams."""
    return user.role in {"admin", "executive"}


def visible_project_ids(db: Session, user: User) -> list[int]:
    """IDs of the projects this user is allowed to open."""
    if sees_all_projects(user):
        return list(db.exec(select(Project.id)).all())
    return list(db.exec(select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)).all())


def load_project(db: Session, user: User, project_id: int) -> Project:
    """Fetch a project, or answer 404 when it doesn't exist or the user isn't on its team.

    (We say "not found" rather than "forbidden" so people can't probe which jobs exist.)
    """
    project = db.get(Project, project_id)
    if project is None or project.id not in visible_project_ids(db, user):
        raise HTTPException(status_code=404, detail="Project not found.")
    return project
