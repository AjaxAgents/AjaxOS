"""Sign-in and permissions.

ELI5:
- Passwords are never stored. We store a "scrypt hash" instead: a one-way scramble
  that lets us check a password is right without being able to read it back.
  (Same scheme the Ajax Submittal Manager uses.)
- When you sign in we make a long random "token", keep it in the database, and put
  it in a browser cookie. Every later request shows the cookie; if the token is in
  our table and not expired, we know who you are.
- `require(tool, level)` is a guard you put on an API route: "only people who may
  WRITE to Submittals get past this point". It also keeps tools that aren't turned on
  yet shut (registry.tool_status), so the server and the menus agree.
- `Throttle` slows down password guessing: too many wrong tries for one email and that
  email has to wait a while (rule ACC-4 in services/accounts.py).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from datetime import timedelta

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session, select

from .config import settings
from .db import get_session
from .models import LoginSession, Project, ProjectMember, User, utcnow
from .registry import TOOLS_BY_ID, allows, tool_status, user_allows, waiting_for

COOKIE_NAME = "ajaxos_session"


# --------------------------------------------------------------------------- passwords


def hash_password(password: str) -> str:
    """Scramble a password with a random salt. The result is safe to store."""
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    """True when `password` scrambles to the same value we stored. Never raises; an empty `stored` (no password chosen
    yet) never matches anything."""
    if not stored or not password:
        return False
    try:
        _, n, r, p, salt_b64, dk_b64 = stored.split("$")
        dk = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(dk, base64.b64decode(dk_b64))
    except Exception:
        return False


_dummy_hash = ""


def waste_a_check(password: str) -> None:
    """Do a full password check against a throw-away hash, so 'no such person' takes as long as 'wrong password' and the
    timing can't reveal who has an account."""
    global _dummy_hash
    if not _dummy_hash:
        _dummy_hash = hash_password(secrets.token_hex(16))
    verify_password(password or "x", _dummy_hash)


class Throttle:
    """Counts recent failed tries per key (an email address) and says when a key has had too many.

    ELI5: like a phone that locks for a while after too many wrong PINs. Kept in memory: one server process (and the
    browser preview) is all AjaxOS runs, and a restart simply forgets old mistakes.
    """

    def __init__(self, limit: int, window_seconds: int):
        """`limit` failures within `window_seconds` and the key has to wait until the oldest one ages out."""
        self.limit, self.window = limit, window_seconds
        self._fails: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        """This key's failures still inside the window (older ones are forgotten)."""
        cutoff = time.monotonic() - self.window
        recent = [t for t in self._fails.get(key, []) if t > cutoff]
        if recent:
            self._fails[key] = recent
        else:
            self._fails.pop(key, None)
        return recent

    def blocked(self, key: str) -> bool:
        """Has this key used up its tries for now?"""
        return len(self._recent(key)) >= self.limit

    def fail(self, key: str) -> None:
        """Note one more failed try for this key (and tidy up, so the list can't grow without end)."""
        if len(self._fails) > 10_000:
            for k in list(self._fails):
                self._recent(k)
        self._fails.setdefault(key, []).append(time.monotonic())

    def clear(self, key: str) -> None:
        """Forget this key's failures (after a successful sign-in)."""
        self._fails.pop(key, None)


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


def end_user_sessions(db: Session, user_id: int) -> None:
    """Sign one person out everywhere (every browser), e.g. when their password is reset. The caller commits."""
    for sess in db.exec(select(LoginSession).where(LoginSession.user_id == user_id)).all():
        db.delete(sess)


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
        """The check FastAPI runs before the route: is the tool turned on, is this person's role allowed this level on
        it, and are they past the tool's extra lock? If not, a clear 403 saying which."""
        tool = TOOLS_BY_ID.get(tool_id)
        if tool is not None and tool_status(tool) != "live":
            waits = waiting_for(tool)
            detail = f"{tool.name} isn't turned on yet" + (f": it starts working when {' or '.join(waits)} is connected." if waits else ".")
            raise HTTPException(status_code=403, detail=detail)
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
