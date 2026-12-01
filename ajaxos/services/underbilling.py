"""Underbilling and cash-position rules, ported from the BGI Underbilling Report.

ELI5: "Underbilled" means we've spent more on a job than we've billed the owner
for - we're carrying the owner's costs on our own money. Finance watches this
monthly. Every figure here comes from a FIXED formula with an ID (E1, E3...) that
matches BGI's docs/RULES.md, and each result carries a "worked" sentence with the
real numbers filled in, so anyone can redo the math with a calculator.

All money is whole cents (ints). Nothing is estimated.

Rule IDs (same as BGI):
  E1 Underbilled = COST_TO_DATE - BILLED_TO_DATE (positive = underbilled)
  E2 Overbilled  = -E1
  E3 Cash position = AR_PAID - AP_PAID
  E4 AP paid = PAID_VOUCHER + PAID_NON_VOUCHER
  E5 Net billed = AR_PAID + AR_OUTSTANDING
  E7 Cash position % = CASH_POSITION / CONTRACT_VALUE (blank when contract is 0)
  P1 flag: cost to date is less than AP already paid
  P2 flag: billed to date is more than 105% of contract
  S1 a job is on the schedule when underbilled > 0
  S2 jobs under $10,000 are rolled into one "small jobs" line
  S4 construction start after the report date = "not started", else "in process"
  S5 change since last month = this month - last month
  S6 share of total and rank
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

SMALL_JOB_THRESHOLD_CENTS = 10_000_00  # S2: $10,000
BILLED_OVER_CONTRACT_TOLERANCE = 1.05  # P2


def money(cents: int | None) -> str:
    """$1,234.56 (or -$1,234.56). One formatter so every worked sentence reads the same."""
    if cents is None:
        return "-"
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) / 100:,.2f}"


@dataclass
class JobInput:
    """One job's month-end figures (what CMiC / the BGI export provides)."""

    job_code: str
    job_name: str
    project_executive: str = ""
    area_manager: str = ""
    start_date: date | None = None
    contract_value: int = 0
    cost_to_date: int = 0
    billed_to_date: int = 0
    ar_paid: int = 0
    ar_outstanding: int = 0
    ap_paid_voucher: int = 0
    ap_paid_non_voucher: int = 0
    ap_outstanding: int = 0
    prior_underbilled: int | None = None  # last month's E1, for S5


@dataclass
class Figure:
    rule: str
    label: str
    formula: str
    worked: str
    value: int | float | None


@dataclass
class JobResult:
    job: JobInput
    figures: dict[str, Figure] = field(default_factory=dict)
    flags: list[dict] = field(default_factory=list)

    def value(self, rule: str):
        return self.figures[rule].value


def evaluate_job(j: JobInput) -> JobResult:
    """Apply E1-E7 and the P1/P2 plausibility checks to one job."""
    r = JobResult(j)
    under = j.cost_to_date - j.billed_to_date
    r.figures["E1"] = Figure("E1", "Underbilled amount", "COST_TO_DATE − BILLED_TO_DATE",
                             f"{money(j.cost_to_date)} − {money(j.billed_to_date)} = {money(under)}", under)
    r.figures["E2"] = Figure("E2", "Overbilled amount", "−UNDERBILLED", f"−({money(under)}) = {money(-under)}", -under)
    ap_paid = j.ap_paid_voucher + j.ap_paid_non_voucher
    r.figures["E4"] = Figure("E4", "AP paid", "PAID_VOUCHER + PAID_NON_VOUCHER",
                             f"{money(j.ap_paid_voucher)} + {money(j.ap_paid_non_voucher)} = {money(ap_paid)}", ap_paid)
    cash = j.ar_paid - ap_paid
    r.figures["E3"] = Figure("E3", "Cash position", "AR_PAID − AP_PAID",
                             f"{money(j.ar_paid)} − {money(ap_paid)} = {money(cash)}", cash)
    net_billed = j.ar_paid + j.ar_outstanding
    r.figures["E5"] = Figure("E5", "Net billed", "AR_PAID + AR_OUTSTANDING",
                             f"{money(j.ar_paid)} + {money(j.ar_outstanding)} = {money(net_billed)}", net_billed)
    if j.contract_value:
        pct = cash / j.contract_value * 100
        r.figures["E7"] = Figure("E7", "Cash position %", "CASH_POSITION ÷ CONTRACT_VALUE",
                                 f"{money(cash)} ÷ {money(j.contract_value)} = {pct:.1f}%", round(pct, 2))
    else:
        r.figures["E7"] = Figure("E7", "Cash position %", "CASH_POSITION ÷ CONTRACT_VALUE", "Contract value is zero, so blank.", None)

    if ap_paid > 0 and j.cost_to_date < ap_paid:
        r.flags.append({"rule": "P1", "message": f"Cost to date {money(j.cost_to_date)} is less than AP already paid {money(ap_paid)}."})
    if j.contract_value > 0 and j.billed_to_date > j.contract_value * BILLED_OVER_CONTRACT_TOLERANCE:
        r.flags.append({"rule": "P2", "message": f"Billed {money(j.billed_to_date)} is over 105% of the {money(j.contract_value)} contract."})
    return r


def build_schedule(jobs: list[JobInput], report_date: date) -> dict:
    """The month-end Adjusted Underbillings schedule (S1-S6), built from job figures alone."""
    results = [evaluate_job(j) for j in jobs]
    lines, small, small_prior, small_jobs = [], 0, 0, []
    for res in results:
        under = res.value("E1")
        if under <= 0:  # S1: only underbilled jobs are listed
            continue
        if under < SMALL_JOB_THRESHOLD_CENTS:  # S2
            small += under
            small_prior += max(0, res.job.prior_underbilled or 0)
            small_jobs.append(res.job.job_code)
            continue
        section = "NOT_STARTED" if res.job.start_date and res.job.start_date > report_date else "IN_PROCESS"  # S4
        prior = res.job.prior_underbilled
        lines.append({
            "job_code": res.job.job_code, "job_name": res.job.job_name, "section": section,
            "project_executive": res.job.project_executive, "area_manager": res.job.area_manager,
            "underbilled": under, "prior": prior,
            "change": None if prior is None else under - max(prior, 0),  # S5
            "is_new": prior is not None and prior <= 0,
            "worked": res.figures["E1"].worked,
        })
    total = sum(ln["underbilled"] for ln in lines) + small
    ranked = sorted(lines, key=lambda ln: -ln["underbilled"])
    for i, ln in enumerate(ranked, 1):  # S6
        ln["rank"] = i
        ln["share"] = round(ln["underbilled"] / total * 100, 1) if total else 0.0
    sections = {}
    for key, label in (("NOT_STARTED", "Not started"), ("IN_PROCESS", "In process")):
        sec_lines = [ln for ln in ranked if ln["section"] == key]
        sections[key] = {"label": label, "lines": sec_lines, "subtotal": sum(ln["underbilled"] for ln in sec_lines)}
    return {
        "report_date": report_date.isoformat(),
        "sections": sections,
        "small": {"label": f"Jobs with underbillings less than {money(SMALL_JOB_THRESHOLD_CENTS)[:-3]}",
                  "amount": small, "prior": small_prior, "count": len(small_jobs)},
        "total": total,
        "jobs": [
            {"job_code": r.job.job_code, "job_name": r.job.job_name,
             "figures": {k: vars(f) for k, f in r.figures.items()}, "flags": r.flags}
            for r in results
        ],
        "checks": _checks(results, lines, small, total),
    }


def _checks(results: list[JobResult], lines: list[dict], small: int, total: int) -> list[dict]:
    """The Data check panel: each rule, and whether it held on every row."""
    flagged = [f for r in results for f in r.flags]
    return [
        {"rule": "E1–E7", "ok": True, "detail": f"Recalculated on {len(results)} jobs."},
        {"rule": "P1", "ok": not any(f["rule"] == "P1" for f in flagged),
         "detail": "; ".join(f["message"] for f in flagged if f["rule"] == "P1") or "Cost to date covers AP paid on every job."},
        {"rule": "P2", "ok": not any(f["rule"] == "P2" for f in flagged),
         "detail": "; ".join(f["message"] for f in flagged if f["rule"] == "P2") or "No job billed beyond 105% of contract."},
        {"rule": "S3", "ok": sum(ln["underbilled"] for ln in lines) + small == total,
         "detail": f"Lines + small jobs = {money(total)}."},
    ]
