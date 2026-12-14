"""Sign in, sign out, and "who am I?".

ELI5: the login form posts an email + password here. If they match, we hand the
browser a cookie (see security.py). `/api/auth/me` lets the website ask "who is
signed in?" whenever it loads.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlmodel import Session, select

from ..config import settings
from ..db import get_session
from ..models import User
from ..registry import ROLES
from ..security import COOKIE_NAME, current_user, end_session, start_session, verify_password
from ..services.seed import DEMO_PASSWORD, DEMO_GUEST, DEMO_USERS

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginBody(BaseModel):
    """What the sign-in form sends: an email and a password."""
    email: str
    password: str


def user_out(u: User) -> dict:
    """What the browser is allowed to know about a user (never the password hash)."""
    initials = "".join(part[0] for part in u.name.split()[:2]).upper()
    return {"id": u.id, "email": u.email, "name": u.name, "title": u.title, "role": u.role,
            "role_label": ROLES.get(u.role, {}).get("label", u.role), "initials": initials}


@router.post("/login")
def login(body: LoginBody, response: Response, db: Session = Depends(get_session)) -> dict:
    """Sign in: check the email and password, start a session and hand the browser its session cookie. Gives the same
    error for 'no such person' and 'wrong password' so nobody can fish for emails."""
    user = db.exec(select(User).where(User.email == body.email.strip().lower())).first()
    # Same message for "no such user" and "wrong password", so the form can't be used to probe emails.
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="That email and password don't match.")
    sess = start_session(db, user)
    response.set_cookie(COOKIE_NAME, sess.token, httponly=True, samesite="lax", secure=settings.secure_cookies,
                        max_age=settings.session_hours * 3600, path="/")
    return user_out(user)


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


@router.get("/demo-accounts")
def demo_accounts() -> list[dict]:
    """The sign-in page lists these so people can try each role. Empty when demo mode is off."""
    if not settings.demo_mode:
        return []
    return [{"email": e, "name": n, "title": t, "role": r, "role_label": ROLES[r]["label"], "password": DEMO_PASSWORD}
            for e, n, t, r in [*DEMO_USERS, DEMO_GUEST]]
