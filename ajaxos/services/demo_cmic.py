"""Demo CMiC month-end exports: three months of a made-up company-wide UNDERBILLING_CASHPOSITION report.

ELI5: until the real CMiC export is loaded, the Underbilling page needs something to show. This
builds three month-ends of fictional jobs in exactly the export's layout (same columns, sub-jobs
in BigQuery's format), including the AjaxOS demo projects so their Billing pages agree. A few
rows are wrong on purpose (a misreported underbilling, cost below AP paid, billing over the
contract, a job row that doesn't add up to its sub-jobs) so the data checks have work to do.
Every name and number here is invented.
"""
from __future__ import annotations

import json
import random
from datetime import date, timedelta

from sqlmodel import Session, select

from ..models import BillingPeriod, CmicExportLoad, Project
from . import cmic_snapshots
from . import underbilling_report as ub

NAMES = [
    "Cedar Ridge Middle School", "Northgate Medical Pavilion", "Harborview Parking Deck", "Lakeside Senior Living", "Pinecrest Library Renovation",
    "Riverbend Water Treatment Upgrade", "Summit Ridge Fire Station 9", "Oak Hollow Elementary Addition", "Eastport Logistics Center",
    "Meadowbrook Rec Center", "Westfield Courthouse Annex", "Bayshore Research Lab", "Granite Falls Clinic", "Copper Creek Apartments",
    "Silver Lake Transit Hub", "Maple Grove High School Gym", "Foxhill Data Hall 2", "Sunset Point Hotel Refresh", "Brookside Police HQ",
    "Ironwood Manufacturing Expansion", "Willow Bend Surgery Center", "Kingsport Terminal Canopy", "Elm Street Office Tower",
    "Clearwater Student Housing", "Redstone Church Fellowship Hall", "Aspen Court Medical Office", "Highland Park Pavilion",
    "Stonebridge Distribution Center", "Juniper Bay Marina Building", "Crescent City Arena Seating", "Valley View Clinic TI", "Dockside Food Hall",
]
PX = ["Evelyn Carter", "Martin Hale", "Rosa Delgado", "Ken Okafor"]
AREA = ["Dana Whitfield", "Luis Ortega", "Grace Lin"]
SPLIT = [("02", "GC's", 0.14), ("03", "GR's", 0.06), ("04", "Trades", 0.70), ("06", "Insurances", 0.05)]  # main keeps the rest


def _month_ends(today: date, n: int) -> list[date]:
    """The last n month-ends before today, oldest first (the demo's three months of CMiC exports)."""
    out, d = [], today.replace(day=1) - timedelta(days=1)
    while len(out) < n:
        out.append(d)
        d = d.replace(day=1) - timedelta(days=1)
    return sorted(out)


def _sub(code: str, name: str, **m: float) -> dict:
    """One SUBJOB_DETAIL entry in BigQuery's JSON layout (positional, see underbilling_report.SUB_FIELDS)."""
    vals = {k: 0 for k in ub.SUB_MONEY} | {k: v for k, v in m.items()}
    f = [code, name, "I", None, vals["contract"], None, None, None, None, None, None, vals["cost"], vals["billed"],
         round(vals["cost"] - vals["billed"], 2), vals["net_bill"], vals["cum_bill"], vals["ar_paid"], vals["ar_out"], vals["ap_paid"],
         vals["ap_v"], vals["ap_nv"], vals["ap_out"], int(m.get("ap_open", 0)), None, None, None]
    return {"v": {"f": [{"v": None if x is None else str(x)} for x in f]}}


def record(code: str, name: str, px: str, area: str, start: date, month_end: date, contract: float, cost: float, billed: float,
           ar_paid: float, ap_paid: float, ap_out: float, ap_open: int, rng: random.Random) -> dict:
    """One job row of the export, with sub-jobs that add up to it (rule E6)."""
    ar_out = round(billed - ar_paid, 2)
    subs, rest_paid, rest_out = [], ap_paid, ap_out
    for suffix, label, share in SPLIT:
        paid, out = round(ap_paid * share, 2), round(ap_out * share, 2)
        voucher = round(paid * (0.9 if label == "Trades" else 0.2), 2)
        subs.append(_sub(code + suffix, f"{name} - {label}", ap_paid=paid, ap_v=voucher, ap_nv=round(paid - voucher, 2), ap_out=out,
                         ap_open=rng.randint(0, 6) if label == "Trades" else 0))
        rest_paid, rest_out = round(rest_paid - paid, 2), round(rest_out - out, 2)
    rest_v = round(rest_paid * 0.5, 2)
    subs.insert(0, _sub(code, name, contract=contract, cost=cost, billed=billed, net_bill=billed, cum_bill=billed, ar_paid=ar_paid,
                        ar_out=ar_out, ap_paid=rest_paid, ap_v=rest_v, ap_nv=round(rest_paid - rest_v, 2), ap_out=rest_out))
    ap_v = round(sum(float(s["v"]["f"][19]["v"]) for s in subs), 2)
    ap_nv = round(ap_paid - ap_v, 2)
    cash = round(ar_paid - ap_paid, 2)
    return {
        "BU_CODE": "500", "JOB_CODE": code, "JOB_NAME": name, "PX": px, "RD": "Southeast", "RD_2": area,
        "AR_STATUS_DESCRIPTION": "Open", "CONTRACT_VALUE": contract, "START_DATE": start.isoformat(),
        "COST_TO_DATE": cost, "BILLED_TO_DATE": billed, "UNDERBILLED_AMOUNT": round(cost - billed, 2),
        "OVERBILLED_AMOUNT": round(billed - cost, 2), "BILLING_POSITION": "Underbilled" if cost > billed else "Overbilled",
        "NET_BILL_AMOUNT": billed, "CUM_BILL_AMOUNT": billed, "AR_PAID_AMOUNT": ar_paid, "AR_OUTSTANDING_AMOUNT": ar_out,
        "AP_PAID_AMOUNT": ap_paid, "PAID_AMOUNT_VOUCHER": ap_v, "PAID_AMOUNT_NON_VOUCHER": ap_nv, "AP_OUTSTANDING_AMOUNT": ap_out,
        "AP_OPEN_COUNT": sum(int(s["v"]["f"][22]["v"]) for s in subs), "CASH_POSITION": cash,
        "CASH_POSITION_PERCENT": round(cash / contract, 10) if contract else None, "AP_CALCULATION_DATE": month_end.isoformat(),
        "LAST_AR_POST_DATE": (month_end - timedelta(days=rng.randint(2, 20))).isoformat(),
        "LAST_JBB_POST_DATE": (month_end - timedelta(days=rng.randint(1, 12))).isoformat(),
        "JOB_AND_SUBJOB_COUNT": len(subs), "SUBJOB_DETAIL": json.dumps({"v": subs}),
    }


def build(db: Session, today: date) -> dict[date, list[dict]]:
    """Make fictional CMiC month-end exports for the demo: the demo projects plus made-up jobs, with a few planted data
    errors so the checks have something to catch. Same every time (fixed random seed)."""
    rng = random.Random(4242)
    month_ends = _month_ends(today, 3)
    out: dict[date, list[dict]] = {m: [] for m in month_ends}
    # The AjaxOS demo projects, from their own Billing & Cash months.
    for p in db.exec(select(Project).order_by(Project.number)).all():
        for m in month_ends:
            bp = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == p.id, BillingPeriod.period_end == m)).first()
            if bp is None or not p.cmic_job_code:
                continue
            c = lambda x: round(x / 100, 2)  # noqa: E731
            ap_paid = c(bp.ap_paid_voucher_cents + bp.ap_paid_non_voucher_cents)
            out[m].append(record(p.cmic_job_code, p.name, p.project_executive, p.project_manager, p.start_date or m, m,
                                 c(bp.contract_value_cents), c(bp.cost_to_date_cents), c(bp.billed_to_date_cents), c(bp.ar_paid_cents),
                                 ap_paid, c(bp.ap_outstanding_cents), rng.randint(2, 9), rng))
    # Made-up jobs across the company, moving month to month.
    for i, name in enumerate(NAMES):
        code = f"{23 + i % 4}{100 + i * 7}"
        contract = round(rng.uniform(0.8, 48) * 1e6, 2)
        not_started = i % 9 == 4
        start = month_ends[-1] + timedelta(days=rng.randint(20, 160)) if not_started else month_ends[0] - timedelta(days=rng.randint(60, 900))
        progress = rng.uniform(0.05, 0.85)
        ratio = rng.choice([0.93, 0.96, 0.985, 0.995, 1.01, 1.03, 1.06, 0.97])
        px, area = PX[i % len(PX)], AREA[i % len(AREA)]
        for k, m in enumerate(month_ends):
            if not_started:
                cost = round(rng.uniform(12e3, 90e3) * (k + 1), 2)
                billed = 0.0 if i % 2 else round(cost * 0.4, 2)
            else:
                p_now = min(1.0, progress + 0.035 * k)
                cost = round(contract * p_now, 2)
                billed = round(cost * (ratio + rng.uniform(-0.012, 0.012)), 2)
                if i % 11 == 7:  # a few jobs sit just under $10,000 (the small-jobs line)
                    billed = round(cost - rng.uniform(1500, 9500), 2)
            ar_paid = round(billed * rng.uniform(0.8, 0.92), 2)
            ap_paid = round(cost * rng.uniform(0.74, 0.86), 2)
            out[m].append(record(code, name, px, area, start, m, contract, cost, billed, ar_paid, ap_paid,
                                 round(cost * rng.uniform(0.05, 0.1), 2), rng.randint(0, 12), rng))
    # Mistakes for the data checks to find (latest month only).
    latest = out[month_ends[-1]]
    fictional = latest[-len(NAMES):]
    fictional[2]["UNDERBILLED_AMOUNT"] = round(fictional[2]["UNDERBILLED_AMOUNT"] + 2500, 2)  # E1: misreported
    fictional[2]["OVERBILLED_AMOUNT"] = -fictional[2]["UNDERBILLED_AMOUNT"]
    j = fictional[5]  # P1: cost below what has already been paid out
    j["AP_PAID_AMOUNT"] = round(j["COST_TO_DATE"] * 1.04, 2)
    j["PAID_AMOUNT_VOUCHER"] = round(j["AP_PAID_AMOUNT"] - j["PAID_AMOUNT_NON_VOUCHER"], 2)
    j["CASH_POSITION"] = round(j["AR_PAID_AMOUNT"] - j["AP_PAID_AMOUNT"], 2)
    j["CASH_POSITION_PERCENT"] = round(j["CASH_POSITION"] / j["CONTRACT_VALUE"], 10)
    j = fictional[8]  # P2: billed beyond 105% of the contract
    j["BILLED_TO_DATE"] = round(j["CONTRACT_VALUE"] * 1.08, 2)
    j["UNDERBILLED_AMOUNT"] = round(j["COST_TO_DATE"] - j["BILLED_TO_DATE"], 2)
    j["OVERBILLED_AMOUNT"] = -j["UNDERBILLED_AMOUNT"]
    j = fictional[12]  # E6: the job row doesn't add up to its sub-jobs
    j["COST_TO_DATE"] = round(j["COST_TO_DATE"] + 1200, 2)
    j["UNDERBILLED_AMOUNT"] = round(j["COST_TO_DATE"] - j["BILLED_TO_DATE"], 2)
    j["OVERBILLED_AMOUNT"] = -j["UNDERBILLED_AMOUNT"]
    return out


def ensure_demo_cmic(db: Session, today: date | None = None) -> bool:
    """Load the demo exports once, if no CMiC export has ever been loaded. Returns True when it did."""
    if db.exec(select(CmicExportLoad)).first() is not None:
        return False
    for m, records in build(db, today or date.today()).items():
        header = list(records[0]) if records else ub.REQUIRED_COLUMNS
        cmic_snapshots.store_export(db, records, header, source="demo", loaded_by="Demo data",
                                    filename="UNDERBILLING_CASHPOSITION_RPT (demo)", as_of=m)
    db.commit()
    return True
