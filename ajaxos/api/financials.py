"""Money routes: budget, change orders, and billing & cash (the company underbilling schedule is api/underbilling.py).

ELI5: these read the CMiC figures AjaxOS has stored and run the BGI formulas on
them. Every number on the Underbilling page can be clicked to show the formula
with the real numbers filled in - so finance can check it by hand.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from ..db import get_session
from ..models import BillingPeriod, BudgetLine, ChangeOrder, User
from ..security import load_project, require
from ..services.status_report import _job_input, financial_summary
from ..services.underbilling import evaluate_job
from .common import today

router = APIRouter(prefix="/api", tags=["financials"])


@router.get("/projects/{pid}/budget")
def budget(pid: int, user: User = Depends(require("budget")), db: Session = Depends(get_session)) -> dict:
    """A project's budget by cost code with the worked-out columns (revised = original + approved changes, variance,
    uncommitted, % spent) and totals."""
    p = load_project(db, user, pid)
    lines = db.exec(select(BudgetLine).where(BudgetLine.project_id == pid).order_by(BudgetLine.cost_code)).all()
    out = []
    for b in lines:
        revised = b.original_cents + b.approved_changes_cents
        out.append({**b.model_dump(), "revised_cents": revised, "variance_cents": revised - b.projected_cents,
                    "uncommitted_cents": revised - b.committed_cents,
                    "pct_spent": round(b.cost_to_date_cents / b.projected_cents * 100, 1) if b.projected_cents else 0})
    return {"lines": out, "summary": financial_summary(db, p, today())}


@router.get("/projects/{pid}/change-orders")
def change_orders(pid: int, user: User = Depends(require("change_orders")), db: Session = Depends(get_session)) -> list[dict]:
    """A project's change orders, in number order."""
    load_project(db, user, pid)
    return [c.model_dump() for c in db.exec(select(ChangeOrder).where(ChangeOrder.project_id == pid).order_by(ChangeOrder.number)).all()]


@router.get("/projects/{pid}/billing")
def billing(pid: int, user: User = Depends(require("billing")), db: Session = Depends(get_session)) -> dict:
    """Every month-end with the BGI formulas applied (underbilled, cash position...)."""
    p = load_project(db, user, pid)
    periods = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == pid).order_by(BillingPeriod.period_end)).all()
    out, prior = [], None
    for bp in periods:
        res = evaluate_job(_job_input(p, bp, prior))
        out.append({**bp.model_dump(), "figures": {k: vars(f) for k, f in res.figures.items()}, "flags": res.flags})
        prior = bp
    return {"periods": out}
