"""The Project Status Report: one snapshot built from every system, with its own fact-check.

ELI5: This is the report executives used to wait a week for. It reads the
schedule (P6), the project-management log (Procore) and the money (CMiC) from the
AjaxOS database, boils each down to the few numbers that matter, and then runs a
list of CHECKS that compare the systems against each other - e.g. "we say the job
is 66% built; have we spent about 66% of the money?" A report that fails a check
says so on its first page instead of hiding it.

`build_report()` returns plain dictionaries (JSON-ready) so the same data can feed
the web page, a PDF, or a frozen monthly snapshot.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from sqlmodel import Session, select

from ..connectors import CONNECTORS
from ..models import (
    RFI, Activity, ActivityLink, BillingPeriod, BudgetLine, ChangeOrder, DailyLog, Delivery, Inspection, ManpowerEntry,
    Project, Submittal, SyncRun,
)
from .cpm import Link, ScheduleLoopError, Task, compute, workdays_between
from .underbilling import JobInput, evaluate_job, money

OPEN_SUBMITTAL = {"Draft", "Open", "Revise & Resubmit"}
WITH_DESIGN = {"Submitted"}
DONE_SUBMITTAL = {"Approved", "Approved as Noted", "Closed", "Rejected"}


def _d(d: date | None) -> str:
    """Dec 01, 2026 -> 'Dec 1, 2026' for sentences people read."""
    return f"{d:%b} {d.day}, {d.year}" if d else "—"


def pct(part: float, whole: float) -> float:
    """part / whole as a percentage with one decimal (0 when the whole is 0)."""
    return round(part / whole * 100, 1) if whole else 0.0


# --------------------------------------------------------------------------- per-system summaries


def schedule_summary(db: Session, project: Project, today: date) -> dict:
    """The schedule part of the status report: % complete, forecast finish against contract, critical path, float, what's
    late and the look-ahead."""
    acts = db.exec(select(Activity).where(Activity.project_id == project.id).order_by(Activity.sort_order)).all()
    if not acts:
        return {"available": False}
    links = db.exec(select(ActivityLink).where(ActivityLink.project_id == project.id)).all()
    total_dur = sum(a.duration_days for a in acts) or 1
    pct_complete = round(sum(a.duration_days * a.pct_complete for a in acts) / total_dur, 1)
    baseline_finish = max((a.baseline_finish for a in acts if a.baseline_finish), default=None)
    forecast_finish = max((a.actual_finish or a.early_finish for a in acts if a.actual_finish or a.early_finish), default=None)
    # Planned % complete today, from the baseline: how much work SHOULD be done by now.
    planned = 0.0
    for a in acts:
        if not a.baseline_start or not a.baseline_finish or a.duration_days == 0:
            continue
        if a.baseline_finish < today:
            planned += a.duration_days
        elif a.baseline_start <= today:
            span = max(workdays_between(a.baseline_start, a.baseline_finish) + 1, 1)
            planned += a.duration_days * min(1.0, (workdays_between(a.baseline_start, today) + 1) / span)
    planned_pct = round(planned / total_dur * 100, 1)

    try:
        cpm = compute([Task(a.id, a.duration_days, a.remaining_days, a.actual_start, a.actual_finish) for a in acts],
                      [Link(ln.predecessor_id, ln.successor_id, ln.kind, ln.lag_days) for ln in links], today,
                      project.contract_completion)
        loop_error = None
    except ScheduleLoopError as exc:
        cpm, loop_error = None, str(exc)

    milestones = []
    for a in acts:
        if a.is_milestone:
            fc = a.actual_finish or a.early_finish
            milestones.append({
                "code": a.code, "name": a.name, "baseline": a.baseline_finish, "forecast": fc, "actual": a.actual_finish is not None,
                "variance_days": workdays_between(a.baseline_finish, fc) if a.baseline_finish and fc else None,
            })
    window = today + timedelta(days=21)
    lookahead = [
        {"code": a.code, "name": a.name, "start": a.actual_start or a.early_start, "finish": a.early_finish,
         "float": a.total_float, "critical": a.is_critical, "pct": a.pct_complete}
        for a in acts if not a.actual_finish and not a.is_milestone and a.early_start and a.early_start <= window
    ]
    neg = [a for a in acts if a.total_float is not None and a.total_float < 0]
    return {
        "available": True,
        "activity_count": len(acts),
        "pct_complete": pct_complete,
        "planned_pct": planned_pct,
        "baseline_finish": baseline_finish,
        "forecast_finish": forecast_finish,
        "contract_completion": project.contract_completion,
        "variance_days": workdays_between(project.contract_completion, forecast_finish) if project.contract_completion and forecast_finish else None,
        "critical_count": sum(1 for a in acts if a.is_critical and not a.actual_finish),
        "negative_float_count": len(neg),
        "worst_float": min((a.total_float for a in neg), default=0),
        "milestones": milestones,
        "lookahead": lookahead[:25],
        "open_ends": (len(cpm.open_starts) + len(cpm.open_finishes)) if cpm else None,
        "out_of_sequence": len(cpm.out_of_sequence) if cpm else None,
        "loop_error": loop_error,
    }


def submittal_summary(db: Session, project: Project, today: date) -> dict:
    """The submittals part of the status report: counts by status, overdue to submit, late back from design, average
    review time, and the ones that threaten critical work."""
    subs = db.exec(select(Submittal).where(Submittal.project_id == project.id)).all()
    acts = {a.id: a for a in db.exec(select(Activity).where(Activity.project_id == project.id)).all()}
    by_status = Counter(s.status for s in subs)
    overdue = [s for s in subs if s.status in OPEN_SUBMITTAL and s.submit_by and s.submit_by < today]
    late_design = [s for s in subs if s.status in WITH_DESIGN and s.due_from_design and s.due_from_design < today]
    review_days = [(s.returned - s.sent_to_design).days for s in subs if s.returned and s.sent_to_design]
    at_risk = [r for r in (procurement_risk(s, acts.get(s.activity_id), today) for s in subs) if r and r["at_risk"]]
    return {
        "total": len(subs),
        "by_status": dict(by_status),
        "open": sum(by_status[s] for s in OPEN_SUBMITTAL),
        "with_design": sum(by_status[s] for s in WITH_DESIGN),
        "overdue_from_subs": len(overdue),
        "overdue_from_design": len(late_design),
        "avg_review_days": round(sum(review_days) / len(review_days), 1) if review_days else None,
        "at_risk": sorted(at_risk, key=lambda r: -r["days_short"])[:10],
        "unlinked": sum(1 for s in subs if not s.activity_id),
    }


def procurement_risk(s: Submittal, act: Activity | None, today: date) -> dict | None:
    """Will this material show up in time for the work it feeds?

    ELI5: approval date (or when we expect it) + the supplier's lead time = when it
    can be on site. If that lands after the install activity starts, it's at risk.
    """
    if act is None or s.status in DONE_SUBMITTAL or act.actual_start:
        return None
    need = (act.early_start or act.baseline_start)
    if need is None:
        return None
    if s.status in WITH_DESIGN and s.due_from_design:
        approval = max(s.due_from_design, today)
    else:  # still with the subcontractor: they submit, then design review takes ~14 days
        approval = max(s.submit_by or today, today) + timedelta(days=14)
    arrives = approval + timedelta(days=s.lead_time_days)
    short = (arrives - need).days
    return {
        "id": s.id, "number": s.number, "title": s.title, "status": s.status, "activity": f"{act.code} {act.name}",
        "need_by": need, "expected_approval": approval, "expected_on_site": arrives, "days_short": short, "at_risk": short > 0,
    }


def rfi_summary(db: Session, project: Project, today: date) -> dict:
    """The RFIs part of the status report: open and overdue counts, average days to answer, and cost/schedule impacts."""
    rfis = db.exec(select(RFI).where(RFI.project_id == project.id)).all()
    open_ = [r for r in rfis if r.status == "Open"]
    closed = [r for r in rfis if r.status == "Closed" and r.closed and r.created]
    return {
        "total": len(rfis),
        "open": len(open_),
        "overdue": sum(1 for r in open_ if r.due and r.due < today),
        "avg_days_to_answer": round(sum((r.closed - r.created).days for r in closed) / len(closed), 1) if closed else None,
        "open_cost_impact": sum(r.cost_impact_cents for r in open_ if r.cost_impact == "Yes"),
        "open_schedule_days": sum(r.schedule_impact_days for r in open_ if r.schedule_impact == "Yes"),
        "oldest_open": sorted(({"id": r.id, "number": r.number, "subject": r.subject, "days_open": (today - r.created).days, "ball_in_court": r.ball_in_court}
                               for r in open_ if r.created), key=lambda x: -x["days_open"])[:5],
    }


def field_summary(db: Session, project: Project, today: date) -> dict:
    """The field part of the status report: manpower over the last 30 days, logs filed, deliveries and inspections."""
    logs = db.exec(select(DailyLog).where(DailyLog.project_id == project.id, DailyLog.log_date >= today - timedelta(days=30))
                   .order_by(DailyLog.log_date)).all()
    series = []
    for log in logs:
        crew = db.exec(select(ManpowerEntry).where(ManpowerEntry.log_id == log.id)).all()
        series.append({"date": log.log_date, "workers": sum(c.workers for c in crew), "hours": sum(c.workers * c.hours for c in crew)})
    last7 = [p["workers"] for p in series if p["date"] > today - timedelta(days=7)]
    dels = db.exec(select(Delivery).where(Delivery.project_id == project.id)).all()
    ins = db.exec(select(Inspection).where(Inspection.project_id == project.id)).all()
    results = [i for i in ins if i.status in ("Passed", "Failed", "Partial")]
    return {
        "manpower_series": series,
        "avg_workers_7d": round(sum(last7) / len(last7)) if last7 else 0,
        "logs_last_30": len(logs),
        "deliveries_next_7": sum(1 for d in dels if today <= d.delivery_date <= today + timedelta(days=7) and d.status in ("Approved", "Needs review")),
        "deliveries_today": sum(1 for d in dels if d.delivery_date == today and d.status not in ("Cancelled", "Rejected")),
        "deliveries_needing_review": sum(1 for d in dels if d.status == "Needs review"),
        "no_shows_30d": sum(1 for d in dels if d.status == "No-show" and d.delivery_date >= today - timedelta(days=30)),
        "inspections_upcoming": sorted(({"type": i.inspection_type, "date": i.scheduled_date, "status": i.status}
                                        for i in ins if i.status in ("Requested", "Scheduled") and i.scheduled_date),
                                       key=lambda x: x["date"])[:6],
        "inspection_pass_rate": pct(sum(1 for i in results if i.status == "Passed"), len(results)) if results else None,
    }


def financial_summary(db: Session, project: Project, today: date) -> dict:
    """The money part of the status report: budget (original, revised, projected), change orders, billing and cash, and
    underbilling with the same formulas as the Underbilling tool."""
    lines = db.exec(select(BudgetLine).where(BudgetLine.project_id == project.id)).all()
    cos = db.exec(select(ChangeOrder).where(ChangeOrder.project_id == project.id)).all()
    periods = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == project.id).order_by(BillingPeriod.period_end)).all()
    original = sum(b.original_cents for b in lines)
    revised = sum(b.original_cents + b.approved_changes_cents for b in lines)
    projected = sum(b.projected_cents for b in lines)
    out = {
        "contract_value": project.contract_value_cents,
        "original_budget": original,
        "revised_budget": revised,
        "committed": sum(b.committed_cents for b in lines),
        "cost_to_date": sum(b.cost_to_date_cents for b in lines),
        "projected_cost": projected,
        "projected_variance": revised - projected,  # positive = under budget
        "co_approved": sum(c.amount_cents for c in cos if c.status == "Approved"),
        "co_pending": sum(c.amount_cents for c in cos if c.status == "Pending"),
        "co_pending_count": sum(1 for c in cos if c.status == "Pending"),
        "by_category": {},
        "s_curve": [{"period": p.period_end, "planned": p.planned_cost_to_date_cents, "actual": p.cost_to_date_cents,
                     "billed": p.billed_to_date_cents} for p in periods],
        "billing": None,
    }
    for b in lines:
        cat = out["by_category"].setdefault(b.category, {"budget": 0, "cost": 0, "projected": 0})
        cat["budget"] += b.original_cents + b.approved_changes_cents
        cat["cost"] += b.cost_to_date_cents
        cat["projected"] += b.projected_cents
    if periods:
        last = periods[-1]
        prior = periods[-2] if len(periods) > 1 else None
        res = evaluate_job(_job_input(project, last, prior))
        out["billing"] = {
            "period_end": last.period_end,
            "figures": {k: vars(f) for k, f in res.figures.items()},
            "flags": res.flags,
            "change_from_prior": (res.value("E1") - (prior.cost_to_date_cents - prior.billed_to_date_cents)) if prior else None,
        }
    return out


def _job_input(project: Project, p: BillingPeriod, prior: BillingPeriod | None) -> JobInput:
    """One billing month turned into the underbilling engine's input for this project."""
    return JobInput(
        job_code=project.cmic_job_code or project.number, job_name=project.name, project_executive=project.project_executive,
        start_date=project.start_date, contract_value=p.contract_value_cents, cost_to_date=p.cost_to_date_cents,
        billed_to_date=p.billed_to_date_cents, ar_paid=p.ar_paid_cents, ar_outstanding=p.ar_outstanding_cents,
        ap_paid_voucher=p.ap_paid_voucher_cents, ap_paid_non_voucher=p.ap_paid_non_voucher_cents,
        ap_outstanding=p.ap_outstanding_cents,
        prior_underbilled=(prior.cost_to_date_cents - prior.billed_to_date_cents) if prior else None,
    )


# --------------------------------------------------------------------------- cross-checks


def run_checks(project: Project, sched: dict, subs: dict, fin: dict, field: dict, db: Session, today: date) -> list[dict]:
    """Each check: id, what it tests, pass/fail, the evidence, and which systems it compares."""
    checks = []

    def add(cid, label, ok, detail, systems, warn=False):
        """Record one validation check: its id, what it checks, pass/warn/fail, the detail, and which systems it compared."""
        checks.append({"id": cid, "label": label, "ok": ok, "level": "pass" if ok else ("warn" if warn else "fail"),
                       "detail": detail, "systems": systems})

    if sched.get("available"):
        add("SCH-1", "Schedule logic has no loops", sched["loop_error"] is None, sched["loop_error"] or "CPM forward/backward pass completed.", ["P6"])
        add("SCH-2", "Every activity is tied in (no open ends)", sched["open_ends"] == 0,
            f"{sched['open_ends']} activities without a predecessor or successor.", ["P6"], warn=True)
        add("SCH-3", "Progress follows the logic", sched["out_of_sequence"] == 0,
            f"{sched['out_of_sequence']} activities started before a predecessor finished.", ["P6"], warn=True)
        add("SCH-4", "Forecast meets the contract completion date", (sched["variance_days"] or 0) <= 0,
            f"Forecast {_d(sched['forecast_finish'])} vs contract {_d(sched['contract_completion'])} "
            f"({sched['variance_days']:+d} working days).", ["P6", "CMiC"], warn=(sched["variance_days"] or 0) <= 10)
    add("SUB-1", "Every submittal feeds a schedule activity", subs["unlinked"] == 0,
        f"{subs['unlinked']} of {subs['total']} submittals have no linked activity.", ["Procore", "P6"], warn=True)
    add("SUB-2", "No submittal threatens an install date", not subs["at_risk"],
        f"{len(subs['at_risk'])} submittals will land after the work they feed." if subs["at_risk"] else "Approval + lead time fits every install date.",
        ["Procore", "P6"], warn=True)
    if fin["revised_budget"]:
        gap = abs(fin["revised_budget"] - fin["contract_value"]) / fin["contract_value"] * 100 if fin["contract_value"] else 0
        add("FIN-1", "Budget matches the contract (incl. approved changes)", gap <= 1.0,
            f"Budget {money(fin['revised_budget'])} vs contract {money(fin['contract_value'])} ({gap:.2f}% apart).", ["CMiC"], warn=gap <= 3)
        if fin["s_curve"]:
            last = fin["s_curve"][-1]
            ok = fin["cost_to_date"] >= last["actual"]
            add("FIN-2", "Cost to date never goes backwards", ok,
                f"Job cost today {money(fin['cost_to_date'])} vs {_d(last['period'])} month-end {money(last['actual'])}.", ["CMiC"])
        if sched.get("available") and fin["projected_cost"]:
            spent = fin["cost_to_date"] / fin["projected_cost"] * 100
            gap = spent - sched["pct_complete"]
            add("X-1", "Money spent tracks work in place", abs(gap) <= 10,
                f"{spent:.1f}% of forecast cost spent vs {sched['pct_complete']:.1f}% complete by schedule ({gap:+.1f} pts).",
                ["CMiC", "P6"], warn=abs(gap) <= 15)
        if fin["billing"]:
            flags = fin["billing"]["flags"]
            add("FIN-3", "Billing passes BGI plausibility rules (P1, P2)", not flags,
                "; ".join(f["message"] for f in flags) or "Cost covers AP paid; billing within 105% of contract.", ["CMiC"])
    # Daily logs: every working day in the last two weeks should have a submitted log.
    logged = {d for d in db.exec(select(DailyLog.log_date).where(DailyLog.project_id == project.id, DailyLog.status == "Submitted",
                                                                 DailyLog.log_date >= today - timedelta(days=14))).all()}
    expected = [today - timedelta(days=i) for i in range(1, 15) if (today - timedelta(days=i)).weekday() < 5
                and (project.start_date is None or today - timedelta(days=i) >= project.start_date)]
    missing = [d for d in expected if d not in logged]
    add("FLD-1", "A daily log was submitted every working day", not missing,
        f"Missing: {', '.join(d.strftime('%b %d') for d in missing[:5])}" if missing else f"{len(expected)} of {len(expected)} days logged.",
        ["Procore"], warn=len(missing) <= 2)
    return checks


# --------------------------------------------------------------------------- the report


def health(sched: dict, fin: dict) -> dict:
    """Plain-language traffic light for the cover page."""
    reasons = []
    var = sched.get("variance_days") or 0
    if var > 10:
        reasons.append(f"forecast finish is {var} working days past the contract date")
    elif var > 0:
        reasons.append(f"forecast finish is {var} working days late")
    if fin.get("revised_budget") and fin["projected_cost"] > fin["revised_budget"] * 1.02:
        reasons.append(f"forecast cost is ${(fin['projected_cost'] - fin['revised_budget']) / 100:,.0f} over budget")
    if var > 10 or len(reasons) >= 2:
        status = "Behind"
    elif reasons:
        status = "At risk"
    else:
        status = "On track"
    return {"status": status, "reasons": reasons}


def sources_status(db: Session) -> list[dict]:
    """When each source system (P6, Procore, CMiC) last synced successfully, and whether it's live or demo."""
    out = []
    for key, label in (("p6", "Primavera P6"), ("procore", "Procore"), ("cmic", "CMiC")):
        last = db.exec(select(SyncRun).where(SyncRun.connector == key, SyncRun.ok == True).order_by(SyncRun.finished_at.desc())).first()  # noqa: E712
        out.append({"key": key, "label": label, "mode": CONNECTORS[key].mode, "last_sync": last.finished_at if last else None})
    return out


def build_report(db: Session, project: Project, today: date | None = None) -> dict:
    """The whole status report for a project: schedule, submittals, RFIs, field and money summaries, the cross-system
    validation checks, and an overall health verdict."""
    today = today or date.today()
    sched = schedule_summary(db, project, today)
    subs = submittal_summary(db, project, today)
    rfis = rfi_summary(db, project, today)
    field = field_summary(db, project, today)
    fin = financial_summary(db, project, today)
    checks = run_checks(project, sched, subs, fin, field, db, today)
    return {
        "as_of": today,
        "project": {"id": project.id, "number": project.number, "name": project.name, "client": project.client,
                    "city": project.city, "state": project.state, "stage": project.stage, "sector": project.sector,
                    "project_manager": project.project_manager, "superintendent": project.superintendent,
                    "project_executive": project.project_executive, "start_date": project.start_date},
        "health": health(sched, fin),
        "sources": sources_status(db),
        "schedule": sched,
        "submittals": subs,
        "rfis": rfis,
        "field": field,
        "financial": fin,
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
    }
