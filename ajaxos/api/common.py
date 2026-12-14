"""Small helpers shared by every API module.

ELI5: little tools that several routes need - turning a database row into a plain
dictionary, writing an audit note, reading "today".
"""
from __future__ import annotations

from datetime import date
from typing import Any

from sqlmodel import Session, SQLModel

from ..models import AuditEvent, User


def today() -> date:
    """One place to ask for today's date (tests can patch this)."""
    return date.today()


def row(obj: SQLModel, **extra: Any) -> dict:
    """A database row as a plain dict, plus any extra computed fields."""
    data = obj.model_dump()
    data.update(extra)
    return data


def audit(db: Session, user: User, action: str, target: str = "", project_id: int | None = None, detail: Any = None) -> None:
    """Write a permanent 'who did what' note. Call it next to every change."""
    db.add(AuditEvent(user_id=user.id, project_id=project_id, action=action, target=target, detail=detail))


def apply_changes(obj: SQLModel, changes: dict, allowed: set[str]) -> dict:
    """Copy only the permitted fields from a request onto a record; return what actually changed."""
    changed = {}
    for key, value in changes.items():
        if key in allowed and getattr(obj, key) != value:
            changed[key] = {"from": _plain(getattr(obj, key)), "to": _plain(value)}
            setattr(obj, key, value)
    return changed


def _plain(v: Any) -> Any:
    """Dates become 'YYYY-MM-DD' text so the audit trail can store them; everything else is kept as is."""
    return v.isoformat() if isinstance(v, date) else v
