"""Sign in, sign out, first-time password setup, and "who am I?".

ELI5: the login form posts an email + password here. If they match, we hand the
browser a cookie (see security.py). `/api/auth/me` lets the website ask "who is
signed in?" whenever it loads. New people (and the first admin of a live site) use
`/api/auth/setup` once: email + one-time setup code + the password they choose
(rules in services/accounts.py). Too many wrong tries for one email and it has to wait.
A live site can point to a separate demo site (`/api/auth/demo-link`) for its "Demo" button.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlmodel import Session, select

from ..config import settings
from ..db import get_session
from ..models import User
from ..registry import ROLES
from ..security import COOKIE_NAME, Throttle, current_user, end_session, start_session, verify_password, waste_a_check
from ..services.accounts import THROTTLE_LIMIT, THROTTLE_MINUTES, finish_setup, password_problem, setup_code_ok
from ..services.seed import DEMO_PASSWORD, DEMO_GUEST, DEMO_USERS
from .common import audit

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ACC-4: wrong passwords and wrong setup codes count together, per email address.
throttle = Throttle(THROTTLE_LIMIT, THROTTLE_MINUTES * 60)
TOO_MANY = f"Too many tries for that email. Wait {THROTTLE_MINUTES} minutes and try again."


class LoginBody(BaseModel):
    """What the sign-in form sends: an email and a password."""
    email: str
    password: str


def user_out(u: User) -> dict:
    """What the browser is allowed to know about a user (never the password hash)."""
    initials = "".join(part[0] for part in u.name.split()[:2]).upper()
    return {"id": u.id, "email": u.email, "name": u.name, "title": u.title, "role": u.role,
            "role_label": ROLES.get(u.role, {}).get("label", u.role), "initials": initials}


def _signed_in(db: Session, user: User, response: Response) -> dict:
    """Start a session for this person and hand the browser its cookie (HTTPS-only on the server, never readable by
    page scripts)."""
    sess = start_session(db, user)
    response.set_cookie(COOKIE_NAME, sess.token, httponly=True, samesite="lax", secure=settings.secure_cookies,
                        max_age=settings.session_hours * 3600, path="/")
    return user_out(user)


@router.post("/login")
def login(body: LoginBody, response: Response, db: Session = Depends(get_session)) -> dict:
    """Sign in: check the email and password, start a session and hand the browser its session cookie. Gives the same
    error (and takes the same time) for 'no such person' and 'wrong password' so nobody can fish for emails."""
    email = body.email.strip().lower()
    if throttle.blocked(email):
        raise HTTPException(status_code=429, detail=TOO_MANY)
    user = db.exec(select(User).where(User.email == email)).first()
    if user is None:
        waste_a_check(body.password)
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        throttle.fail(email)
        raise HTTPException(status_code=401, detail="That email and password don't match.")
    throttle.clear(email)
    return _signed_in(db, user, response)


class SetupBody(BaseModel):
    """What 'First time here?' sends: your email, the one-time setup code you were given, and the password you chose."""
    email: str
    code: str
    password: str


@router.post("/setup")
def setup(body: SetupBody, response: Response, db: Session = Depends(get_session)) -> dict:
    """Choose your password with a one-time setup code, then you're signed in. The code is used up (rules ACC-1 to
    ACC-3 in services/accounts.py); a wrong email or code gets one plain answer either way."""
    email = body.email.strip().lower()
    if throttle.blocked(email):
        raise HTTPException(status_code=429, detail=TOO_MANY)
    problem = password_problem(body.password, email)
    if problem:
        raise HTTPException(status_code=422, detail=problem)
    user = db.exec(select(User).where(User.email == email)).first()
    if user is None or not setup_code_ok(user, body.code):
        throttle.fail(email)
        raise HTTPException(status_code=400, detail="That email and setup code don't match, or the code has expired.")
    throttle.clear(email)
    finish_setup(db, user, body.code, body.password)
    audit(db, user, "user.password_set", user.email)
    db.commit()
    return _signed_in(db, user, response)


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_session)) -> dict:
    """Sign out: end the session on the server and tell the browser to forget its cookie."""
    end_session(db, request.cookies.get(COOKIE_NAME))
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    """Who am I? The signed-in person's name, role and email, for the top bar."""
    return user_out(user)


@router.get("/demo-link")
def demo_link() -> dict:
    """Where the separate demo site is (AJAXOS_DEMO_URL), for the sign-in page's Demo button. Empty when there's none,
    or when this server is itself the demo (it has its own demo accounts)."""
    return {"url": "" if settings.demo_mode else settings.demo_url}


@router.get("/demo-accounts")
def demo_accounts() -> list[dict]:
    """The sign-in page lists these so people can try each role. Empty when demo mode is off."""
    if not settings.demo_mode:
        return []
    return [{"email": e, "name": n, "title": t, "role": r, "role_label": ROLES[r]["label"], "password": DEMO_PASSWORD}
            for e, n, t, r in [*DEMO_USERS, DEMO_GUEST]]
