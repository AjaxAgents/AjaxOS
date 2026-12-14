"""Monthly scorecard routes: one project's checklist, its history, and the regional view.

ELI5: tick off each monthly deliverable, change a due date or leave a note for one project and
month. History shows how each past month ended up; the regional view lines up every project
you can see for one month. The checklist itself (services/scorecard.py) is shared by all
projects; executives and admins can add or retire items.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import Project, ScorecardEntry, ScorecardItem, User, utcnow
from ..security import load_project, require, visible_project_ids
from ..services import scorecard as sc
from .common import audit, today

router = APIRouter(prefix="/api", tags=["scorecard"])
TOOL = "scorecard"


def _month(month: Optional[str]) -> str:
    """Which month to show ('2026-12'): the one asked for, or this month. Refuses anything that isn't YYYY-MM."""
    m = month or today().strftime("%Y-%m")
    if not sc.MONTH.match(m):
        raise HTTPException(422, "Month must look like 2026-12.")
    return m


def _items(db: Session, include_retired: bool = False) -> list[ScorecardItem]:
    """The monthly checklist's items in order (adding the standard ones the first time), leaving out retired ones unless
    asked."""
    sc.ensure_items(db)
    q = select(ScorecardItem).order_by(ScorecardItem.sort_order, ScorecardItem.id)
    items = db.exec(q).all()
    return items if include_retired else [i for i in items if i.is_active]


def checklist(db: Session, project_id: int, month: str, items: list[ScorecardItem] | None = None) -> list[dict]:
    """One project's checklist for one month: every item with its due date, done or not, who did it, and its status
    (SC-1)."""
    items = items if items is not None else _items(db)
    entries = {e.item_id: e for e in db.exec(select(ScorecardEntry).where(ScorecardEntry.project_id == project_id,
                                                                          ScorecardEntry.month == month)).all()}
    d = today()
    rows = []
    for it in items:
        e = entries.get(it.id)
        due = (e.due if e and e.due else None) or sc.due_date(month, it.due_day)
        done = bool(e and e.done)
        rows.append({"item_id": it.id, "category": it.category, "title": it.title, "source": it.source, "evidence_key": it.evidence,
                     "due": due, "done": done, "completed_at": e.completed_at if e else None, "completed_by": e.completed_by if e else "",
                     "note": e.note if e else "", "status": sc.status(done, due, d)})
    return rows


@router.get("/projects/{pid}/scorecard")
def project_scorecard(pid: int, month: Optional[str] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """A project's monthly scorecard: the checklist, hints from AjaxOS data that an item looks done, and the score."""
    load_project(db, user, pid)
    m = _month(month)
    rows = checklist(db, pid, m)
    hints = sc.evidence(db, pid, m)
    for r in rows:
        r["evidence"] = hints.get(r.pop("evidence_key"), "")
    return {"month": m, "items": rows, "stats": sc.stats(rows), "categories": sc.CATEGORIES,
            "by_category": {c: sc.stats([r for r in rows if r["category"] == c]) for c in sc.CATEGORIES}}


class EntryBody(BaseModel):
    """Ticking or editing one checklist item: done or not, a different due date, or a note."""
    done: Optional[bool] = None
    due: Optional[date] = None
    clear_due: bool = False
    note: Optional[str] = Field(default=None, max_length=500)


@router.patch("/projects/{pid}/scorecard/{month}/{item_id}")
def update_entry(pid: int, month: str, item_id: int, body: EntryBody, user: User = Depends(require(TOOL, "write")),
                 db: Session = Depends(get_session)) -> dict:
    """Tick, untick or edit one checklist item for one month (who and when are recorded and audited)."""
    p = load_project(db, user, pid)
    m = _month(month)
    item = db.get(ScorecardItem, item_id)
    if item is None:
        raise HTTPException(404, "Deliverable not found.")
    e = db.exec(select(ScorecardEntry).where(ScorecardEntry.project_id == pid, ScorecardEntry.month == m,
                                             ScorecardEntry.item_id == item_id)).first() or ScorecardEntry(project_id=pid, month=m, item_id=item_id)
    changed = {}
    if body.done is not None and body.done != e.done:
        e.done = body.done
        e.completed_at, e.completed_by = (utcnow(), user.name) if body.done else (None, "")
        changed["done"] = body.done
    if body.clear_due and e.due is not None:
        e.due, changed["due"] = None, None
    elif body.due is not None and body.due != e.due:
        e.due, changed["due"] = body.due, body.due.isoformat()
    if body.note is not None and body.note != e.note:
        e.note, changed["note"] = body.note.strip(), "edited"
    if changed:
        db.add(e)
        audit(db, user, "scorecard.update", f"{p.number} {m} {item.title}", pid, changed)
        db.commit()
    row = next(r for r in checklist(db, pid, m) if r["item_id"] == item_id)
    row.pop("evidence_key")
    return row


@router.get("/projects/{pid}/scorecard-history")
def history(pid: int, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> list[dict]:
    """A project's score for every month it has entries, newest first."""
    load_project(db, user, pid)
    items = _items(db)
    months = {today().strftime("%Y-%m")} | set(db.exec(select(ScorecardEntry.month).where(ScorecardEntry.project_id == pid)).all())
    return [{"month": m, **sc.stats(checklist(db, pid, m, items))} for m in sorted(months, reverse=True)]


@router.get("/scorecard/regional")
def regional(month: Optional[str] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> dict:
    """Every visible project's score for one month side by side - the regional scorecard."""
    m = _month(month)
    items = _items(db)
    ids = visible_project_ids(db, user)
    projects = db.exec(select(Project).where(col(Project.id).in_(ids)).order_by(Project.number)).all()
    rows = []
    for p in projects:
        cl = checklist(db, p.id, m, items)
        rows.append({"project_id": p.id, "number": p.number, "name": p.name, "project_manager": p.project_manager, **sc.stats(cl),
                     "by_category": {c: sc.stats([r for r in cl if r["category"] == c])["rate"] for c in sc.CATEGORIES}})
    return {"month": m, "projects": rows, "categories": sc.CATEGORIES}


@router.get("/scorecard/export")
def export(month: Optional[str] = None, user: User = Depends(require(TOOL)), db: Session = Depends(get_session)) -> list[dict]:
    """Every visible project x every month with entries (plus the chosen month) x every item, for a CSV."""
    m = _month(month)
    items = _items(db)
    ids = visible_project_ids(db, user)
    projects = db.exec(select(Project).where(col(Project.id).in_(ids)).order_by(Project.number)).all()
    months = {m} | set(db.exec(select(ScorecardEntry.month).where(col(ScorecardEntry.project_id).in_(ids))).all())
    out = []
    for p in projects:
        for mm in sorted(months):
            for r in checklist(db, p.id, mm, items):
                out.append({"project": f"{p.number} {p.name}", "month": mm, "category": r["category"], "deliverable": r["title"],
                            "due": r["due"], "status": r["status"], "completed_at": r["completed_at"], "completed_by": r["completed_by"],
                            "note": r["note"]})
    return out


class ItemBody(BaseModel):
    """A new checklist item: its title, category, the day of the month it's due and where it comes from."""
    title: str = Field(min_length=2, max_length=120)
    category: str
    due_day: int = Field(ge=1, le=31)
    source: str = Field(default="Custom", max_length=60)


def _can_edit_checklist(user: User) -> None:
    """Only executives and administrators may change the shared checklist itself."""
    if user.role not in ("admin", "executive"):
        raise HTTPException(403, "Only executives and administrators change the shared checklist.")


@router.post("/scorecard/items")
def add_item(body: ItemBody, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Add an item to the shared monthly checklist (executives and admins only)."""
    _can_edit_checklist(user)
    if body.category not in sc.CATEGORIES:
        raise HTTPException(422, f"Category must be one of: {', '.join(sc.CATEGORIES)}.")
    items = _items(db, include_retired=True)
    it = ScorecardItem(title=body.title.strip(), category=body.category, due_day=body.due_day, source=body.source.strip() or "Custom",
                       sort_order=max((i.sort_order for i in items), default=0) + 1)
    db.add(it)
    db.flush()
    audit(db, user, "scorecard.item.add", it.title, None, {"category": it.category, "due_day": it.due_day})
    db.commit()
    db.refresh(it)
    return it.model_dump()


@router.delete("/scorecard/items/{item_id}")
def retire_item(item_id: int, user: User = Depends(require(TOOL, "write")), db: Session = Depends(get_session)) -> dict:
    """Retire (hide) a deliverable from now on; past months keep their records."""
    _can_edit_checklist(user)
    it = db.get(ScorecardItem, item_id)
    if it is None:
        raise HTTPException(404, "Deliverable not found.")
    it.is_active = False
    db.add(it)
    audit(db, user, "scorecard.item.retire", it.title)
    db.commit()
    return {"ok": True}
