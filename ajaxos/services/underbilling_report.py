"""The company underbilling report: the BGI engine, rule for rule, on CMiC's month-end export.

ELI5: once a month CMiC produces one row per job (UNDERBILLING_CASHPOSITION_RPT) with what the
job has cost, what we've billed, what the owner has paid and what we've paid out, plus a
breakdown by sub-job. This file reads that export (from an uploaded spreadsheet or straight
from BigQuery), re-does every formula itself instead of trusting the file's own totals, sorts
each sub-job's AP into categories (GCs, GRs, Trades, Insurance...), and builds the month-end
Adjusted Underbillings schedule the CFO issues. Ported from BGI's web/src/engine.js; the rule
IDs and wording match BGI's docs/RULES.md, so both tools always agree.

Money is whole cents. Formulas on the export (checked against the file within 2 cents):
  E1 underbilled = COST_TO_DATE - BILLED_TO_DATE (positive = underbilled)   E2 overbilled = -E1
  E3 cash position = AR_PAID - AP_PAID      E4 AP paid = PAID_VOUCHER + PAID_NON_VOUCHER
  E5 net billed = AR_PAID + AR_OUTSTANDING  E6 job row = sum of its sub-jobs
  E7 cash position % = CASH_POSITION / CONTRACT_VALUE (blank when the contract is zero)
Plausibility: P1 cost to date >= AP already paid; P2 billed <= 105% of contract.
Schedule: S1 listed when underbilled > 0; S2 under $10,000 rolls into one small-jobs line;
  S3 subtotals and total add up (printed whole dollars: $0.50 per line allowed);
  S4 construction start after the report date = not started, else in process;
  S5 change = this month - last month (new / cleared lines); S6 share of total and rank.
Against an issued schedule: X0 every schedule job is in the export; X1 the export agrees within $1.

AjaxOS adds one thing BGI lists on its roadmap: last month's figures come from last month's
stored export, so an issued schedule file is optional rather than required.
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

SMALL_JOB_THRESHOLD_DOLLARS = 10_000  # S2
BILLED_OVER_CONTRACT_TOLERANCE = 1.05  # P2
IDENTITY_TOLERANCE_CENTS = 2  # E1-E7: rounding allowance when re-checking the export's own math
SCHEDULE_MATCH_TOLERANCE_DOLLARS = 1  # X1: the schedule is printed in whole dollars

REQUIRED_COLUMNS = [
    "BU_CODE", "JOB_CODE", "JOB_NAME", "PX", "CONTRACT_VALUE", "START_DATE",
    "COST_TO_DATE", "BILLED_TO_DATE", "UNDERBILLED_AMOUNT", "OVERBILLED_AMOUNT",
    "NET_BILL_AMOUNT", "AR_PAID_AMOUNT", "AR_OUTSTANDING_AMOUNT",
    "AP_PAID_AMOUNT", "PAID_AMOUNT_VOUCHER", "PAID_AMOUNT_NON_VOUCHER",
    "AP_OUTSTANDING_AMOUNT", "AP_OPEN_COUNT", "CASH_POSITION", "SUBJOB_DETAIL",
]
OPTIONAL_COLUMNS = ["RD", "RD_2", "AR_STATUS_DESCRIPTION", "LAST_AR_POST_DATE", "LAST_JBB_POST_DATE", "AP_CALCULATION_DATE",
                    "BILLING_POSITION", "CUM_BILL_AMOUNT", "CASH_POSITION_PERCENT", "JOB_AND_SUBJOB_COUNT"]
EXPORT_SHEET = "UNDERBILLING_DATA"

# Positional layout of each SUBJOB_DETAIL entry (the BigQuery struct order BGI documents).
SUB_FIELDS = ["code", "name", "status", "ar_status", "contract", "act_start", "est_start", "act_compl", "est_compl",
              "start", "end", "cost", "billed", "under", "net_bill", "cum_bill", "ar_paid", "ar_out", "ap_paid", "ap_v", "ap_nv",
              "ap_out", "ap_open", "last_jbb", "last_ar", "ap_calc"]
SUB_MONEY = ["contract", "cost", "billed", "under", "net_bill", "cum_bill", "ar_paid", "ar_out", "ap_paid", "ap_v", "ap_nv", "ap_out"]


class ReportError(ValueError):
    """The input can't be used; the message says what's wrong in plain words."""


# --------------------------------------------------------------------------- primitives


def cents(v: Any) -> int:
    """Whole cents, rounded exactly like BGI (JavaScript's Math.round of value x 100).

    Spreadsheet numbers are binary floats, so they go through the same float maths as BGI.
    BigQuery NUMERIC values arrive as exact decimals and are rounded exactly.
    """
    if v is None or v == "" or isinstance(v, bool):
        return 0
    if isinstance(v, Decimal):
        return int(math.floor(v * 100 + Decimal("0.5")))
    if isinstance(v, (int, float)):
        n = float(v)
    else:
        try:
            n = float(re.sub(r"[$,\s]", "", str(v)))
        except ValueError:
            return 0
    if not math.isfinite(n):
        return 0
    return int(math.floor(n * 100 + 0.5))


def text(v: Any) -> str:
    """Any cell as trimmed text ('' for empty)."""
    return "" if v is None else str(v).strip()


def iso_date(v: Any) -> str | None:
    """'YYYY-MM-DD' from an Excel serial number, a date, or 'YYYY-MM-DD...' / 'M/D/YY(YY)' text."""
    if v is None or v == "" or isinstance(v, bool):
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (int, float, Decimal)):
        n = float(v)
        if n < 1 or n > 2958465:
            return None
        return (date(1970, 1, 1) + timedelta(days=math.floor(n) - 25569)).isoformat()
    s = str(v).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m[1]}-{m[2]}-{m[3]}"
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", s)
    if m:
        y = 2000 + int(m[3]) if len(m[3]) == 2 else int(m[3])
        return f"{y}-{int(m[1]):02d}-{int(m[2]):02d}"
    return None


def dollars(c: int) -> int:
    """Cents to whole dollars, rounded like the printed schedule (JavaScript Math.round)."""
    return int(math.floor(c / 100 + 0.5))


# --------------------------------------------------------------------------- AP categories


CATEGORIES = [
    ("GC", "GCs", "General conditions", True), ("GR", "GRs", "General requirements", True),
    ("GCGR", "GCs / GRs combined", "Sub-job that holds general conditions and general requirements together", False),
    ("TRADES", "Trades", "Trade contractors / cost of work", True), ("INS", "Insurance", "Insurance", True),
    ("PRECON", "Precon", "Preconstruction", False), ("PAYROLL", "Payroll", "Payroll", False),
    ("NR", "Non-reimbursable", "Non-reimbursable cost", False), ("FEE", "GMP / fee", "GMP and fee sub-jobs", False),
    ("ODP", "Owner direct purchase", "Owner direct purchase (ODP)", False),
    ("SEC", "Ops / exec", "Operations and executive sub-jobs (98 / 99)", False), ("EST", "Estimating", "Estimating (ES) job", False),
    ("OTHER", "Other sub-jobs", "Sub-jobs whose name does not state a category", False),
    ("MAIN", "Main job number", "Posted to the main job number, not to a category sub-job", False),
]
CATEGORY_BY_ID = {c[0]: {"id": c[0], "label": c[1], "long": c[2], "requested": c[3], "order": i} for i, c in enumerate(CATEGORIES)}

# First match wins; tested against the end of the sub-job's name (BGI's CATEGORY_RULES).
CATEGORY_RULES = [
    ("INS", re.compile(r"insur", re.I)),
    ("NR", re.compile(r"non[\s-]*r(ei|ie)mb|noon\s+reimb|\bNRs?\b", re.I)),
    ("GCGR", re.compile(r"GC'?s?\s*(/|&|and)?\s*GR'?s?\s*$", re.I)),
    ("GR", re.compile(r"\bGR'?s?\s*$|general\s+req", re.I)),
    ("GC", re.compile(r"\bGC'?s?\s*$|general\s+cond", re.I)),
    ("TRADES", re.compile(r"trades?\s*$|cost\s+of\s+(the\s+)?work|\bCOW\s*$", re.I)),
    ("PRECON", re.compile(r"pre-?\s?con", re.I)),
    ("PAYROLL", re.compile(r"payroll|\bPR\s*$", re.I)),
    ("FEE", re.compile(r"\bGMP\s*$|\bfee\s*$", re.I)),
    ("ODP", re.compile(r"\bODP\s*$", re.I)),
    ("SEC", re.compile(r"\bops\b|\bexec\b|bonus|commission", re.I)),
]


def categorize(sub_code: str, sub_name: str, job_code: str) -> str:
    """Which AP category a sub-job belongs to, from its name (and number for 98/99 and ES)."""
    if sub_code == job_code:
        return "MAIN"
    name = text(sub_name)
    for cat, rx in CATEGORY_RULES:
        if rx.search(name):
            return cat
    suffix = sub_code[len(job_code):] if sub_code.startswith(job_code) else ""
    if suffix in ("98", "99"):
        return "SEC"
    if re.search(r"ES$", sub_code, re.I):
        return "EST"
    return "OTHER"


# --------------------------------------------------------------------------- the export


@dataclass
class Job:
    """One job from CMiC's month-end export: who and where (BU, PX, region...), every money figure in cents, its sub-
    jobs, and which data checks (E1-E7, P1-P2) it passes."""
    code: str
    name: str = ""
    bu: str = ""
    px: str = ""
    rd: str = ""
    rd2: str = ""
    ar_status: str = ""
    start_date: str | None = None
    last_ar_post: str | None = None
    last_bill_post: str | None = None
    ap_calc_date: str | None = None
    has_contract: bool = False
    contract: int = 0
    cost: int = 0
    billed: int = 0
    under_reported: int = 0
    over_reported: int = 0
    position: str = ""
    net_bill: int = 0
    cum_bill: int = 0
    ar_paid: int = 0
    ar_out: int = 0
    ap_paid: int = 0
    ap_v: int = 0
    ap_nv: int = 0
    ap_out: int = 0
    ap_open: int = 0
    cash_reported: int = 0
    cash_pct_reported: float | None = None
    sub_count: int = 0
    subs: list[dict] = field(default_factory=list)
    # Worked out here, never trusted from the file:
    under: int = 0  # E1
    cash: int = 0  # E3
    cash_pct: float | None = None  # E7
    checks: dict[str, bool] = field(default_factory=dict)

    def as_dict(self) -> dict:
        """The job's fields as plain data."""
        return dict(self.__dict__)


@dataclass
class Export:
    """One whole month-end export read in: every job, the same jobs by code, any problems reading it, its month-end, and
    the AP calculation dates seen."""
    jobs: list[Job]
    by_code: dict[str, Job]
    problems: list[str]
    as_of: str | None
    ap_calc_dates: dict[str, int]


def _sub_entries(raw: Any) -> list[list]:
    """SUBJOB_DETAIL as a list of value lists, from BigQuery's JSON text or from struct dicts."""
    if raw in (None, ""):
        return []
    if isinstance(raw, (list, tuple)):  # straight from BigQuery: a list of structs (dicts, in field order)
        return [list(x.values()) if isinstance(x, dict) else list(x) for x in raw]
    parsed = json.loads(raw) if isinstance(raw, str) else raw
    entries = parsed.get("v") if isinstance(parsed, dict) else None
    out = []
    for e in entries if isinstance(entries, list) else []:
        f = e.get("v", {}).get("f") if isinstance(e, dict) and isinstance(e.get("v"), dict) else None
        out.append([x.get("v") if isinstance(x, dict) else None for x in f] if isinstance(f, list) else None)
    return out


def parse_subjobs(raw: Any, job_code: str, problems: list[str]) -> list[dict]:
    """Read a job's SUBJOB_DETAIL column (BigQuery's JSON list of sub-jobs) into rows with money in cents. Notes a
    problem instead of crashing if it can't be read."""
    try:
        entries = _sub_entries(raw)
    except (ValueError, TypeError, AttributeError):
        problems.append(f"Job {job_code}: SUBJOB_DETAIL could not be read.")
        return []
    out = []
    for f in entries:
        if not f or len(f) < len(SUB_FIELDS):
            problems.append(f"Job {job_code}: a sub-job entry has an unexpected layout.")
            continue
        s = {k: f[i] for i, k in enumerate(SUB_FIELDS)}
        for k in SUB_MONEY:
            s[k] = cents(s[k])
        s["code"], s["name"] = text(s["code"]), text(s["name"])
        try:
            s["ap_open"] = int(float(s["ap_open"])) if s["ap_open"] not in (None, "") else 0
        except (TypeError, ValueError):
            s["ap_open"] = 0
        for k in ("status", "ar_status"):
            s[k] = text(s[k])
        for k in ("act_start", "est_start", "act_compl", "est_compl", "start", "end", "last_jbb", "last_ar", "ap_calc"):
            s[k] = iso_date(s[k])
        s["category"] = categorize(s["code"], s["name"], job_code)
        out.append(s)
    return out


def _near(a: int, b: int) -> bool:
    """Are two cent amounts within the 2-cent rounding tolerance the identity checks allow?"""
    return abs(a - b) <= IDENTITY_TOLERANCE_CENTS


def _sum_subs(job: Job, key: str) -> int:
    """Add up one figure across a job's sub-jobs."""
    return sum(s[key] for s in job.subs)


def export_checks(job: Job) -> dict[str, bool]:
    """E1-E7 (the file's own math) and P1-P2 (can the figure be right) for one job."""
    c = {
        "E1": _near(job.under_reported, job.cost - job.billed),
        "E2": _near(job.over_reported, -job.under_reported),
        "E3": _near(job.cash_reported, job.ar_paid - job.ap_paid),
        "E4": _near(job.ap_paid, job.ap_v + job.ap_nv),
        "E5": _near(job.net_bill, job.ar_paid + job.ar_out),
        "E6": not job.subs or all(_near(getattr(job, k), _sum_subs(job, s)) for k, s in (
            ("cost", "cost"), ("billed", "billed"), ("net_bill", "net_bill"), ("ar_paid", "ar_paid"),
            ("ar_out", "ar_out"), ("ap_paid", "ap_paid"), ("ap_out", "ap_out"))),
        "E7": job.cash_pct_reported is None or job.contract == 0 or abs(job.cash_pct_reported - job.cash / job.contract) < 1e-6,
        "P1": not (job.ap_paid > 0 and job.cost < job.ap_paid),
        "P2": not (job.contract > 0 and job.billed > job.contract * BILLED_OVER_CONTRACT_TOLERANCE),
    }
    return c


def parse_export(rows: list[list]) -> Export:
    """The export as a header row plus one row per job (an .xlsx sheet or a CSV)."""
    if not rows or len(rows) < 2:
        raise ReportError("The Excel sheet is empty.")
    header = [text(h) for h in rows[0]]
    records = []
    for r in rows[1:]:
        if r:
            records.append({h: (r[i] if i < len(r) else None) for i, h in enumerate(header) if h})
    return parse_records(records, header)


def parse_records(records: list[dict], header: list[str] | None = None) -> Export:
    """The export as one dict per job (rows straight from BigQuery, or parsed spreadsheet rows)."""
    present = set(header if header is not None else (records[0].keys() if records else []))
    missing = [c for c in REQUIRED_COLUMNS if c not in present]
    if missing:
        raise ReportError("This does not look like the UNDERBILLING_CASHPOSITION export. Missing column"
                          + ("s" if len(missing) > 1 else "") + ": " + ", ".join(missing) + ".")
    jobs, by_code, problems, ap_calc = [], {}, [], {}
    for r in records:
        code = text(r.get("JOB_CODE"))
        if not code:
            continue
        if code in by_code:
            problems.append(f"Job {code} appears more than once; the first row is used.")
            continue
        pct = r.get("CASH_POSITION_PERCENT")
        j = Job(
            code=code, name=text(r.get("JOB_NAME")), bu=text(r.get("BU_CODE")), px=text(r.get("PX")), rd=text(r.get("RD")),
            rd2=text(r.get("RD_2")), ar_status=text(r.get("AR_STATUS_DESCRIPTION")), start_date=iso_date(r.get("START_DATE")),
            last_ar_post=iso_date(r.get("LAST_AR_POST_DATE")), last_bill_post=iso_date(r.get("LAST_JBB_POST_DATE")),
            ap_calc_date=iso_date(r.get("AP_CALCULATION_DATE")), has_contract=r.get("CONTRACT_VALUE") is not None,
            contract=cents(r.get("CONTRACT_VALUE")), cost=cents(r.get("COST_TO_DATE")), billed=cents(r.get("BILLED_TO_DATE")),
            under_reported=cents(r.get("UNDERBILLED_AMOUNT")), over_reported=cents(r.get("OVERBILLED_AMOUNT")),
            position=text(r.get("BILLING_POSITION")), net_bill=cents(r.get("NET_BILL_AMOUNT")), cum_bill=cents(r.get("CUM_BILL_AMOUNT")),
            ar_paid=cents(r.get("AR_PAID_AMOUNT")), ar_out=cents(r.get("AR_OUTSTANDING_AMOUNT")), ap_paid=cents(r.get("AP_PAID_AMOUNT")),
            ap_v=cents(r.get("PAID_AMOUNT_VOUCHER")), ap_nv=cents(r.get("PAID_AMOUNT_NON_VOUCHER")), ap_out=cents(r.get("AP_OUTSTANDING_AMOUNT")),
            ap_open=_int(r.get("AP_OPEN_COUNT")), cash_reported=cents(r.get("CASH_POSITION")),
            cash_pct_reported=float(pct) if isinstance(pct, (int, float, Decimal)) and not isinstance(pct, bool) else None,
            sub_count=_int(r.get("JOB_AND_SUBJOB_COUNT")),
        )
        j.subs = parse_subjobs(r.get("SUBJOB_DETAIL"), code, problems)
        j.under = j.cost - j.billed  # E1
        j.cash = j.ar_paid - j.ap_paid  # E3
        j.cash_pct = j.cash / j.contract if j.contract != 0 else None  # E7
        j.checks = export_checks(j)
        if j.ap_calc_date:
            ap_calc[j.ap_calc_date] = ap_calc.get(j.ap_calc_date, 0) + 1
        jobs.append(j)
        by_code[code] = j
    if not jobs:
        raise ReportError("The Excel sheet has headers but no job rows.")
    return Export(jobs, by_code, problems, max(ap_calc) if ap_calc else None, ap_calc)


def _int(v: Any) -> int:
    """A number rounded half-up to a whole number, exactly the way BGI's JavaScript does (so both give identical cents)."""
    try:
        n = float(v) if v not in (None, "") else 0.0
        return int(math.floor(n + 0.5)) if math.isfinite(n) else 0
    except (TypeError, ValueError):
        return 0


def ap_by_category(job: Job) -> dict:
    """AP paid and outstanding per category; the four requested categories always show."""
    groups: dict[str, dict] = {}
    for s in job.subs:
        g = groups.setdefault(s["category"], {"id": s["category"], "ap_paid": 0, "ap_v": 0, "ap_nv": 0, "ap_out": 0, "ap_open": 0, "subs": []})
        for k in ("ap_paid", "ap_v", "ap_nv", "ap_out", "ap_open"):
            g[k] += s[k]
        g["subs"].append(s["code"])
    rows = []
    for cid, label, long, requested in CATEGORIES:
        g = groups.get(cid)
        if g is None and not requested:
            continue
        if g is None:
            g = {"id": cid, "ap_paid": 0, "ap_v": 0, "ap_nv": 0, "ap_out": 0, "ap_open": 0, "subs": []}
        if not requested and g["ap_paid"] == 0 and g["ap_out"] == 0:
            continue
        rows.append({**g, "label": label, "long": long, "requested": requested, "present": cid in groups})
    total = sum(r["ap_paid"] for r in rows)
    for r in rows:
        r["share"] = r["ap_paid"] / total if total else 0
    main = next((r["ap_paid"] for r in rows if r["id"] == "MAIN"), 0)
    return {"rows": rows, "total": total, "total_out": sum(r["ap_out"] for r in rows),
            "main_warning": bool(total) and main * 2 >= total}


# --------------------------------------------------------------------------- the schedule

SECTIONS = [
    ("NOT_STARTED", "Jobs not started yet", "Construction start date is after the report date. Cost so far is usually precon or early mobilization."),
    ("SMALL", "Small jobs", "Every job underbilled less than $10,000, rolled into one line."),
    ("IN_PROCESS", "Jobs in process", "Construction has started."),
]
CHECK_TEXT = {
    "E1": ("Underbilled amount = cost to date − billed to date", "UNDERBILLED_AMOUNT = COST_TO_DATE − BILLED_TO_DATE"),
    "E2": ("Overbilled amount is the mirror of underbilled", "OVERBILLED_AMOUNT = −UNDERBILLED_AMOUNT"),
    "E3": ("Cash position = collected from owner − paid out", "CASH_POSITION = AR_PAID_AMOUNT − AP_PAID_AMOUNT"),
    "E4": ("AP paid = voucher + non-voucher payments", "AP_PAID_AMOUNT = PAID_AMOUNT_VOUCHER + PAID_AMOUNT_NON_VOUCHER"),
    "E5": ("Net billed = collected + still owed by owner", "NET_BILL_AMOUNT = AR_PAID_AMOUNT + AR_OUTSTANDING_AMOUNT"),
    "E6": ("Job row = the sum of its sub-jobs", "Each money column on the job row equals the sum of SUBJOB_DETAIL"),
    "E7": ("Cash position % = cash position ÷ contract value", "CASH_POSITION_PERCENT = CASH_POSITION ÷ CONTRACT_VALUE"),
    "P1": ("Cost to date is at least what has already been paid out", "COST_TO_DATE is lower than AP_PAID_AMOUNT"),
    "P2": ("Billed to date does not exceed the contract value", "BILLED_TO_DATE is more than 105% of CONTRACT_VALUE"),
}


def _whole_dollars(v: Any) -> int:
    """Read a whole-dollar amount from the issued schedule's text ('$1,234', '(1,234)' for negatives, '-' for zero)."""
    t = text(v)
    if t in ("", "-"):
        return 0
    neg = bool(re.match(r"^\(.*\)$", t))
    try:
        n = float(re.sub(r"[$,()\s]", "", t))
    except ValueError as exc:
        raise ReportError(f'The schedule file has an amount that is not a number: "{t}".') from exc
    return int(math.floor((-n if neg else n) + 0.5))


def parse_schedule(csv_text: str) -> dict:
    """The CFO's issued month-end schedule (BGI's schedule CSV layout)."""
    rows = [r for r in csv.reader(io.StringIO(str(csv_text).lstrip("﻿"))) if len(r) > 1 or (r and r[0] != "")]
    if len(rows) < 2:
        raise ReportError("The schedule file is empty.")
    header = [text(h).lower() for h in rows[0]]
    col = {h: i for i, h in enumerate(header)}
    period_cols = sorted(h for h in header if re.match(r"^underbilling_\d{4}-\d{2}-\d{2}$", h))
    net_col = next((h for h in header if re.match(r"^net_billing_\d{4}-\d{2}$", h)), None)
    if any(n not in col for n in ("row_type", "section", "job_code", "job_name")) or not period_cols:
        raise ReportError("This does not look like an Underbilling Schedule file. It needs the columns row_type, section, "
                          "job_code, job_name and at least one underbilling_YYYY-MM-DD column.")
    lines, printed = [], {"subtotals": {}, "total": None}
    section_ids = {s[0] for s in SECTIONS}
    for i, r in enumerate(rows[1:], start=2):
        def g(name: str) -> str:
            return text(r[col[name]]) if name in col and col[name] < len(r) else ""
        kind = g("row_type").lower()
        amounts = [_whole_dollars(r[col[h]] if col[h] < len(r) else "") for h in period_cols]
        section = g("section").upper()
        if kind == "subtotal":
            printed["subtotals"][section] = amounts
            continue
        if kind == "total":
            printed["total"] = amounts
            continue
        if kind not in ("job", "small"):
            raise ReportError(f'Schedule row {i} has an unknown row_type "{g("row_type")}".')
        if section not in section_ids:
            raise ReportError(f'Schedule row {i} has an unknown section "{g("section")}".')
        pct = g("billed_to_date_pct")
        lines.append({
            "id": "SMALL" if kind == "small" else g("job_code"), "type": kind, "section": section, "code": g("job_code"),
            "name": g("job_name"), "am": g("area_manager"), "px": g("project_executive"), "amounts": amounts,
            "const_start": iso_date(g("const_start")), "net_billing": _whole_dollars(g(net_col)) if net_col and g(net_col) != "" else None,
            "billed_pct": float(pct) if pct != "" else None, "comment": g("comment"),
        })
    if not lines:
        raise ReportError("The schedule file has no job lines.")
    return {"periods": [h[len("underbilling_"):] for h in period_cols], "net_month": net_col[len("net_billing_"):] if net_col else None,
            "lines": lines, "printed": printed}


def schedule_from_exports(current: Export, as_of: str, prior: Export | None = None, prior_as_of: str | None = None) -> dict:
    """Build the schedule by rule (S1, S2, S4) from this month's export - and last month's, when stored (S5)."""
    threshold = SMALL_JOB_THRESHOLD_DOLLARS * 100
    exports = [(prior, prior_as_of), (current, as_of)] if prior is not None and prior_as_of else [(current, as_of)]
    n = len(exports)
    lines: dict[str, dict] = {}
    small = [0] * n
    for k, (exp, _) in enumerate(exports):
        for j in exp.jobs:
            if j.under <= 0:  # S1
                continue
            if j.under < threshold:  # S2
                small[k] += j.under
                continue
            line = lines.get(j.code)
            if line is None:
                cur = current.by_code.get(j.code) or j
                line = lines[j.code] = {
                    "id": j.code, "type": "job", "code": j.code, "name": cur.name, "am": cur.rd2 or "", "px": cur.px,
                    "amounts": [0] * n, "const_start": cur.start_date, "net_billing": None,
                    "billed_pct": math.floor(cur.billed / cur.contract * 1000 + 0.5) / 10 if cur.contract > 0 else None, "comment": "",
                }
            line["amounts"][k] = dollars(j.under)
    for line in lines.values():  # S4, judged on this month's start date
        line["section"] = "NOT_STARTED" if line["const_start"] and line["const_start"] > as_of else "IN_PROCESS"
    ordered = sorted(lines.values(), key=lambda ln: (-ln["amounts"][-1], -ln["amounts"][0]))
    ordered.append({"id": "SMALL", "type": "small", "section": "SMALL", "code": "", "name": "Jobs with underbillings less than $10,000",
                    "am": "", "px": "", "amounts": [dollars(s) for s in small], "const_start": None, "net_billing": None,
                    "billed_pct": None, "comment": ""})
    return {"periods": [e[1] for e in exports], "net_month": None, "lines": ordered,
            "printed": {"subtotals": {}, "total": None}, "from_export": True}


def _add(a: list[int], b: list[int]) -> list[int]:
    """Add two lists of numbers position by position."""
    return [x + y for x, y in zip(a, b)]


def build_report(schedule: dict, exp: Export | None) -> dict:
    """Sections, totals, change, rank and every check, for a schedule (issued or built) and the export."""
    n = len(schedule["periods"])
    cur, prev = n - 1, n - 2
    as_of = schedule["periods"][cur]
    sections = []
    for sid, title, blurb in SECTIONS:
        sec_lines = [ln for ln in schedule["lines"] if ln["section"] == sid]
        if not sec_lines:
            continue
        computed = [0] * n
        for ln in sec_lines:
            computed = _add(computed, ln["amounts"])
        printed = schedule["printed"]["subtotals"].get(sid)
        tol = max(1, math.ceil(len(sec_lines) / 2))  # S3: whole-dollar lines, up to $0.50 each
        ok = printed is None or all(abs(p - c) <= tol for p, c in zip(printed, computed))
        sections.append({"id": sid, "title": title, "blurb": blurb, "lines": sec_lines, "computed": computed,
                         "subtotal": printed or computed, "printed": printed is not None, "sums_ok": ok, "tolerance": tol})
    total_from_subs = [0] * n
    for s in sections:
        total_from_subs = _add(total_from_subs, s["subtotal"])
    total = schedule["printed"]["total"] or total_from_subs
    total_ok = all(t == f for t, f in zip(total, total_from_subs))

    matched = job_lines = 0
    for ln in schedule["lines"]:
        ln["current"] = ln["amounts"][cur]
        ln["previous"] = ln["amounts"][prev] if prev >= 0 else None
        ln["change"] = ln["current"] - ln["previous"] if prev >= 0 else None  # S5
        ln["is_new"] = prev >= 0 and ln["previous"] == 0 and ln["current"] != 0
        ln["is_cleared"] = prev >= 0 and ln["current"] == 0 and ln["previous"] != 0
        ln["share"] = ln["current"] / total[cur] if total[cur] else 0  # S6
        ln["excel"] = exp.by_code.get(ln["code"]) if ln["type"] == "job" and exp else None
        if ln["type"] == "job":
            job_lines += 1
            matched += ln["excel"] is not None
        ln["section_ok"] = None
        if ln["type"] == "job" and ln["const_start"]:  # S4
            ln["section_ok"] = ("NOT_STARTED" if ln["const_start"] > as_of else "IN_PROCESS") == ln["section"]
        if ln["excel"] is not None:  # X1
            ln["excel_under_dollars"] = max(0, ln["excel"].under) / 100
            ln["excel_agrees"] = abs(ln["excel_under_dollars"] - ln["current"]) <= SCHEDULE_MATCH_TOLERANCE_DOLLARS
        else:
            ln["excel_under_dollars"], ln["excel_agrees"] = None, None
        ln["rank"] = None
    ranked = sorted((ln for ln in schedule["lines"] if ln["type"] == "job" and ln["current"] > 0), key=lambda ln: -ln["current"])
    for i, ln in enumerate(ranked, 1):
        ln["rank"] = i
    return {
        "as_of": as_of, "periods": schedule["periods"], "net_month": schedule.get("net_month"), "cur": cur, "prev": prev,
        "sections": sections, "total": total, "total_ok": total_ok, "lines": schedule["lines"],
        "job_lines": job_lines, "matched": matched, "ranked_count": len(ranked), "from_export": bool(schedule.get("from_export")),
        "export_as_of": exp.as_of if exp else None, "export_stale": (exp.as_of < as_of) if exp and exp.as_of else None,
        "checks": summarize_checks(exp, schedule["lines"]) if exp else None,
    }


def summarize_checks(exp: Export, lines: list[dict]) -> list[dict]:
    """The Data check page: each rule, how many rows it held on, and a few that failed."""
    out = []
    for cid, (title, formula) in CHECK_TEXT.items():
        failed = [j for j in exp.jobs if not j.checks[cid]]
        out.append({"id": cid, "kind": "math" if cid[0] == "E" else "plausible", "title": title, "formula": formula,
                    "total": len(exp.jobs), "failed": len(failed), "examples": [j.code for j in failed[:5]]})
    job_lines = [ln for ln in lines if ln["type"] == "job"]
    with_excel = [ln for ln in job_lines if ln["excel"] is not None]
    out.append({"id": "X0", "kind": "match", "title": "Every job on the schedule is found in the Excel export", "formula": "Matched on job number",
                "total": len(job_lines), "failed": len(job_lines) - len(with_excel),
                "examples": [ln["code"] for ln in job_lines if ln["excel"] is None][:5]})
    disagree = [ln for ln in with_excel if not ln["excel_agrees"]]
    out.append({"id": "X1", "kind": "match", "title": "Excel underbilling agrees with the schedule (within $1)",
                "formula": "max(0, COST_TO_DATE − BILLED_TO_DATE) vs. the schedule figure", "total": len(with_excel),
                "failed": len(disagree), "examples": [ln["code"] for ln in disagree[:5]]})
    sec = [ln for ln in job_lines if ln["section_ok"] is not None]
    bad = [ln for ln in sec if not ln["section_ok"]]
    out.append({"id": "S4", "kind": "schedule", "title": "Each job sits in the section its construction start date calls for",
                "formula": "Start after the report date = not started; otherwise in process", "total": len(sec),
                "failed": len(bad), "examples": [ln["code"] for ln in bad[:5]]})
    return out


def worked(job: Job) -> list[dict]:
    """Every formula for one job with the numbers filled in, and whether the file agreed."""
    def m(c: int | None) -> str:
        """Cents shown as money with two decimals for the worked formulas ('$1,234.56', '-$7.00')."""
        return "—" if c is None else ("-" if c < 0 else "") + f"${abs(c) / 100:,.2f}"
    pct = f"{job.cash_pct * 100:.2f}%" if job.cash_pct is not None else "blank (no contract value)"
    rows = [
        ("E1", job.under, f"{m(job.cost)} − {m(job.billed)} = {m(job.under)}", job.under_reported),
        ("E2", -job.under, f"−({m(job.under)}) = {m(-job.under)}", job.over_reported),
        ("E3", job.cash, f"{m(job.ar_paid)} − {m(job.ap_paid)} = {m(job.cash)}", job.cash_reported),
        ("E4", job.ap_v + job.ap_nv, f"{m(job.ap_v)} + {m(job.ap_nv)} = {m(job.ap_v + job.ap_nv)}", job.ap_paid),
        ("E5", job.ar_paid + job.ar_out, f"{m(job.ar_paid)} + {m(job.ar_out)} = {m(job.ar_paid + job.ar_out)}", job.net_bill),
        ("E6", None, f"{len(job.subs)} sub-jobs: cost {m(_sum_subs(job, 'cost'))}, billed {m(_sum_subs(job, 'billed'))}, "
                     f"AP paid {m(_sum_subs(job, 'ap_paid'))}" if job.subs else "No sub-job detail in the file.", None),
        ("E7", None, f"{m(job.cash)} ÷ {m(job.contract)} = {pct}", None),
    ]
    out = []
    for cid, value, text_, reported in rows:
        out.append({"rule": cid, "label": CHECK_TEXT[cid][0], "formula": CHECK_TEXT[cid][1], "worked": text_,
                    "value": value, "reported": reported, "ok": job.checks[cid]})
    for cid in ("P1", "P2"):
        out.append({"rule": cid, "label": CHECK_TEXT[cid][0], "formula": f"Flagged when {CHECK_TEXT[cid][1]}",
                    "worked": (f"Cost {m(job.cost)} vs AP paid {m(job.ap_paid)}" if cid == "P1"
                               else f"Billed {m(job.billed)} vs 105% of contract {m(int(math.floor(job.contract * BILLED_OVER_CONTRACT_TOLERANCE + 0.5)))}"),
                    "value": None, "reported": None, "ok": job.checks[cid]})
    return out
