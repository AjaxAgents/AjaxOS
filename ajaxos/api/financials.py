"""Money routes: budget, change orders, billing & cash, and the company underbilling schedule.

ELI5: these read the CMiC figures AjaxOS has stored and run the BGI formulas on
them. Every number on the Underbilling page can be clicked to show the formula
with the real numbers filled in - so finance can check it by hand.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlmodel import Session, col, select

from ..db import get_session
from ..models import BillingPeriod, BudgetLine, ChangeOrder, Project, User
from ..security import load_project, require, visible_project_ids
from ..services.status_report import _job_input, financial_summary
from ..services.underbilling import build_schedule, evaluate_job
from .common import today

router = APIRouter(prefix="/api", tags=["financials"])


@router.get("/projects/{pid}/budget")
def budget(pid: int, user: User = Depends(require("budget")), db: Session = Depends(get_session)) -> dict:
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


@router.get("/company/underbilling")
def company_underbilling(period: Optional[date] = None, user: User = Depends(require("underbilling")),
                         db: Session = Depends(get_session)) -> dict:
    """The month-end Adjusted Underbillings schedule across every visible job (BGI rules S1-S6)."""
    pids = visible_project_ids(db, user)
    projects = {p.id: p for p in db.exec(select(Project).where(col(Project.id).in_(pids))).all()}
    all_periods = sorted({bp for bp in db.exec(select(BillingPeriod.period_end).where(col(BillingPeriod.project_id).in_(pids))).all()})
    if not all_periods:
        return {"periods": [], "schedule": None}
    period = period if period in all_periods else all_periods[-1]
    jobs = []
    for pid, p in projects.items():
        cur = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == pid, BillingPeriod.period_end == period)).first()
        if cur is None:
            continue
        prior = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == pid, BillingPeriod.period_end < period)
                        .order_by(col(BillingPeriod.period_end).desc())).first()
        ji = _job_input(p, cur, prior)
        ji.area_manager = p.project_manager
        jobs.append(ji)
    sched = build_schedule(jobs, period)
    sched["project_ids"] = {p.cmic_job_code or p.number: p.id for p in projects.values()}
    return {"periods": [d.isoformat() for d in all_periods], "period": period, "schedule": sched}
