"""Accounts: how real people get into a live AjaxOS (no demo data), and the rules that keep that safe.

ELI5: In demo mode everyone shares one published password. A live site can't work like that, so:
  1. The first administrators are named on the server (AJAXOS_ADMIN_EMAILS). When the server starts, each gets an
     account with NO password ([ensure_admins]).
  2. Nobody can sign in to an account with no password. To choose one you need a one-time SETUP CODE:
     - the very first admin uses the server's own code (AJAXOS_SETUP_CODE, kept as a server secret);
     - everyone else gets a code from an admin, who adds them on the Users page ([issue_setup_code]).
  3. On the sign-in page, "First time here?" takes your email, the code and your new password ([setup_code_ok]).
The admin never learns your password, and AjaxOS keeps only a scramble of each code, never the code itself.

The rules, each with an ID and a test (tests/test_accounts.py):
  ACC-1  An admin-issued setup code works once, for SETUP_CODE_DAYS days.
  ACC-2  The server's own setup code only works for an admin email, and only once per code: after a person has used
         it, that same code never works for them again. (Putting a NEW code on the server is how an operator rescues
         a locked-out admin.)
  ACC-3  A password is at least MIN_PASSWORD characters and isn't the email address.
  ACC-4  After THROTTLE_LIMIT wrong tries for one email in THROTTLE_MINUTES minutes, that email must wait.
  ACC-5  Issuing a new code (a reset) removes the old password and signs that person out everywhere.
  ACC-6  Demo data is only ever added to a demo database: one with nobody in it but demo people.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from ..config import settings
from ..models import User, utcnow
from ..security import end_user_sessions, hash_password

SETUP_CODE_DAYS = 7  # ACC-1
MIN_PASSWORD = 12  # ACC-3
THROTTLE_LIMIT = 8  # ACC-4
THROTTLE_MINUTES = 15  # ACC-4

# Letters and digits that can't be mistaken for each other when read aloud or copied by hand (no 0/O, 1/I/L).
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def normalize_code(code: str) -> str:
    """A setup code as typed, made comparable: capitals, no spaces or dashes ("abcd-efgh" -> "ABCDEFGH")."""
    return "".join(ch for ch in (code or "").upper() if ch.isalnum())


def code_hash(code: str) -> str:
    """The scramble of a setup code that we store instead of the code (sha256 is enough: codes are long and random)."""
    return hashlib.sha256(normalize_code(code).encode()).hexdigest()


def new_setup_code() -> str:
    """A fresh random setup code, like "K7QM-2XRA-9DPW" (12 characters, about 59 bits of chance)."""
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))
    return "-".join(raw[i:i + 4] for i in (0, 4, 8))


def _aware(dt: datetime | None) -> datetime | None:
    """Treat a time read back from the database as UTC (SQLite forgets the time zone)."""
    return dt.replace(tzinfo=UTC) if dt is not None and dt.tzinfo is None else dt


def setup_pending(user: User) -> bool:
    """Does this person hold an unused, unexpired admin-issued setup code?"""
    expires = _aware(user.setup_expires_at)
    return bool(user.setup_code_hash) and expires is not None and expires > utcnow()


def issue_setup_code(db: Session, user: User) -> str:
    """Give a person a new one-time setup code and return it (shown once to the admin, never stored).

    ACC-5: this also removes any password they had and signs them out everywhere, so a reset really resets. The
    caller audits and commits.
    """
    code = new_setup_code()
    user.setup_code_hash = code_hash(code)
    user.setup_expires_at = utcnow() + timedelta(days=SETUP_CODE_DAYS)
    user.password_hash = ""
    db.add(user)
    if user.id is not None:
        end_user_sessions(db, user.id)
    return code


def setup_code_ok(user: User, code: str) -> bool:
    """Is `code` a valid setup code for this person right now? (ACC-1 for admin-issued codes, ACC-2 for the server's.)"""
    if not user.is_active or not normalize_code(code):
        return False
    if setup_pending(user) and hmac.compare_digest(code_hash(code), user.setup_code_hash):
        return True
    return server_code_ok(user, code)


def server_code_ok(user: User, code: str) -> bool:
    """ACC-2: is `code` the server's own setup code, for a named admin who hasn't already used this very code?"""
    server_code = normalize_code(settings.setup_code)
    return bool(server_code) and user.email in settings.admin_emails and user.server_code_used != code_hash(server_code) \
        and hmac.compare_digest(normalize_code(code), server_code)


def password_problem(password: str, email: str) -> str | None:
    """Why this new password isn't allowed (ACC-3), or None when it's fine."""
    if len(password or "") < MIN_PASSWORD:
        return f"Use at least {MIN_PASSWORD} characters."
    if len(password) > 200:
        return "That password is too long."
    if password.strip().lower() == (email or "").strip().lower():
        return "Your password can't be your email address."
    return None


def finish_setup(db: Session, user: User, code: str, password: str) -> None:
    """Save the person's chosen password and use up the setup code they used (it can't be used again). Caller commits."""
    if server_code_ok(user, code):
        user.server_code_used = code_hash(settings.setup_code)
    user.password_hash = hash_password(password)
    user.password_set_at = utcnow()
    user.setup_code_hash, user.setup_expires_at = "", None
    db.add(user)


def name_from_email(email: str) -> str:
    """A first guess at someone's name from their address ("jack.lund@x.com" -> "Jack Lund"); they're an admin anyway."""
    local = email.split("@", 1)[0]
    return " ".join(part.capitalize() for part in local.replace("_", ".").replace("-", ".").split(".") if part) or email


def ensure_admins(db: Session) -> list[str]:
    """Make sure every AJAXOS_ADMIN_EMAILS address has an account and is an administrator. Returns the emails it added.

    New accounts have no password: the person sets one with the server's setup code (ACC-2). Existing people on the
    list are raised to admin if they aren't already; nobody is ever lowered from here.
    """
    added = []
    for email in settings.admin_emails:
        user = db.exec(select(User).where(User.email == email)).first()
        if user is None:
            db.add(User(email=email, name=name_from_email(email), role="admin", password_hash=""))
            added.append(email)
        elif user.role != "admin":
            user.role = "admin"
            db.add(user)
    db.commit()
    return added


def is_demo_database(db: Session, demo_emails: set[str]) -> bool:
    """ACC-6: may demo data go into this database? Only if it's empty or every account in it is a demo account.

    So switching demo mode on by mistake over a live database adds nothing made-up next to real records.
    """
    emails = db.exec(select(User.email)).all()
    return all(e in demo_emails for e in emails)
