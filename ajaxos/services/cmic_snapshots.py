"""CMiC month-end exports: load them, keep one per month, and build the underbilling report from them.

ELI5: each month finance gets CMiC's UNDERBILLING_CASHPOSITION export - one row per job with its
cost, billing, cash and AP figures, plus the same broken down by sub-job. This file takes that
export from wherever it comes from (an uploaded .xlsx or .csv, or BigQuery), stores every job's
row exactly as CMiC gave it, and hands the stored months to the BGI engine
(services/underbilling_report.py). Because every month is kept, last month's figures (rule S5)
come from last month's export: no hand-made schedule file is needed, though one can still be
loaded to check the issued schedule against CMiC (rules X0, X1, S3, S4).

A load also updates each matching AjaxOS project's Billing & Cash month (matched on the
project's CMiC job code), so the project pages show CMiC's official month-end figures.
"""
from __future__ import annotations

import csv
import hashlib
import io
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlmodel import Session, col, select

from ..models import BillingPeriod, CmicExportLoad, CmicJobRecord, IssuedSchedule, Project, utcnow
from . import underbilling_report as ub
from .xlsx import XlsxError, read_workbook

MAX_UPLOAD_BYTES = 60 * 1024 * 1024


def json_safe(v: Any) -> Any:
    """A BigQuery or spreadsheet value as plain JSON (decimals keep every digit as text)."""
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, dict):
        return {k: json_safe(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [json_safe(x) for x in v]
    return v


# --------------------------------------------------------------------------- reading a file


def records_from_file(filename: str, data: bytes) -> tuple[list[dict], list[str], str]:
    """(records, header, sheet) from an uploaded .xlsx (sheet UNDERBILLING_DATA, else the first) or .csv."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ub.ReportError("That file is larger than 60 MB, which is not a normal export.")
    name = filename.lower()
    if name.endswith(".csv") or (data[:2] != b"PK" and not name.endswith((".xlsx", ".xlsm"))):
        text = data.decode("utf-8-sig", errors="replace")
        rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
        sheet = ""
    else:
        try:
            wb = read_workbook(data, ub.EXPORT_SHEET)
        except XlsxError as exc:
            raise ub.ReportError(str(exc)) from exc
        rows, sheet = wb["rows"], wb["sheet_name"]
    if len(rows) < 2:
        raise ub.ReportError("The Excel sheet is empty.")
    header = [ub.text(h) for h in rows[0]]
    records = [{h: (r[i] if i < len(r) else None) for i, h in enumerate(header) if h} for r in rows[1:] if r]
    return records, header, sheet


# --------------------------------------------------------------------------- storing


def store_export(db: Session, records: list[dict], header: list[str], *, source: str, loaded_by: str, filename: str = "",
                 sheet: str = "", as_of: date | None = None, raw: bytes = b"") -> CmicExportLoad:
    """Check an export with the BGI engine, then keep it as that month's figures. Raises ReportError."""
    records = [json_safe(r) for r in records]
    exp = ub.parse_records(records, header)
    month_end = as_of or (date.fromisoformat(exp.as_of) if exp.as_of else None)
    if month_end is None:
        raise ub.ReportError("The export has no AP_CALCULATION_DATE, so say which month-end it is for.")
    for old in db.exec(select(CmicExportLoad).where(CmicExportLoad.as_of == month_end, CmicExportLoad.active == True)).all():  # noqa: E712
        old.active = False
        db.add(old)
        for rec in db.exec(select(CmicJobRecord).where(CmicJobRecord.load_id == old.id)).all():
            db.delete(rec)
    load = CmicExportLoad(as_of=month_end, source=source, filename=filename, sheet=sheet, loaded_by=loaded_by,
                          jobs=len(exp.jobs), problems=exp.problems[:200], sha256=hashlib.sha256(raw).hexdigest() if raw else "")
    db.add(load)
    db.flush()
    by_code = {ub.text(r.get("JOB_CODE")): r for r in records}
    for j in exp.jobs:
        db.add(CmicJobRecord(load_id=load.id, as_of=month_end, job_code=j.code, job_name=j.name, px=j.px,
                             underbilled_cents=j.under, contract_cents=j.contract, record=by_code[j.code]))
    if source != "demo":
        feed_billing(db, exp, month_end, source)
    return load


def feed_billing(db: Session, exp: ub.Export, month_end: date, source: str) -> int:
    """Write CMiC's month-end figures into each matching AjaxOS project's Billing & Cash (by CMiC job code)."""
    fed = 0
    for p in db.exec(select(Project).where(col(Project.cmic_job_code).is_not(None))).all():
        j = exp.by_code.get((p.cmic_job_code or "").strip())
        if j is None:
            continue
        sid = f"{j.code}|{month_end.isoformat()}"
        bp = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == p.id, BillingPeriod.period_end == month_end)).first()
        if bp is None:
            bp = BillingPeriod(project_id=p.id, period_end=month_end)
        bp.contract_value_cents, bp.cost_to_date_cents, bp.billed_to_date_cents = j.contract, j.cost, j.billed
        bp.ar_paid_cents, bp.ar_outstanding_cents = j.ar_paid, j.ar_out
        bp.ap_paid_voucher_cents, bp.ap_paid_non_voucher_cents, bp.ap_outstanding_cents = j.ap_v, j.ap_nv, j.ap_out
        bp.source, bp.source_id, bp.synced_at = "cmic", sid, utcnow()
        db.add(bp)
        fed += 1
    return fed


def store_schedule(db: Session, csv_text: str, filename: str, loaded_by: str) -> IssuedSchedule:
    """Keep the CFO's issued schedule for its month (the X checks compare it with CMiC)."""
    sched = ub.parse_schedule(csv_text)
    month_end = date.fromisoformat(sched["periods"][-1])
    for old in db.exec(select(IssuedSchedule).where(IssuedSchedule.as_of == month_end, IssuedSchedule.active == True)).all():  # noqa: E712
        old.active = False
        db.add(old)
    s = IssuedSchedule(as_of=month_end, filename=filename, loaded_by=loaded_by, csv_text=csv_text)
    db.add(s)
    return s


# --------------------------------------------------------------------------- reading back


def months(db: Session) -> list[date]:
    """Every month-end that has a CMiC export loaded, oldest first."""
    return sorted({d for d in db.exec(select(CmicExportLoad.as_of).where(CmicExportLoad.active == True)).all()})  # noqa: E712


def active_load(db: Session, month_end: date) -> CmicExportLoad | None:
    """The export in use for a month-end (the newest active one if it was loaded more than once)."""
    return db.exec(select(CmicExportLoad).where(CmicExportLoad.as_of == month_end, CmicExportLoad.active == True)  # noqa: E712
                   .order_by(col(CmicExportLoad.loaded_at).desc(), col(CmicExportLoad.id).desc())).first()


def export_for(db: Session, month_end: date) -> tuple[ub.Export, CmicExportLoad] | None:
    """A month-end's stored CMiC rows read back into the underbilling engine's Export (jobs, sub-jobs, problems), plus
    which load they came from."""
    load = active_load(db, month_end)
    if load is None:
        return None
    records = [r.record for r in db.exec(select(CmicJobRecord).where(CmicJobRecord.load_id == load.id).order_by(CmicJobRecord.id)).all()]
    header = list(dict.fromkeys(k for r in records for k in r))
    return ub.parse_records(records, header), load


def issued_schedule(db: Session, month_end: date) -> IssuedSchedule | None:
    """The CFO's issued schedule in use for a month-end, if one was loaded."""
    return db.exec(select(IssuedSchedule).where(IssuedSchedule.as_of == month_end, IssuedSchedule.active == True)  # noqa: E712
                   .order_by(col(IssuedSchedule.loaded_at).desc(), col(IssuedSchedule.id).desc())).first()


def load_info(load: CmicExportLoad | None) -> dict | None:
    """A loaded export's label: month-end, where it came from, file name, who loaded it, how many jobs, any problems."""
    if load is None:
        return None
    return {"id": load.id, "as_of": load.as_of, "source": load.source, "filename": load.filename, "sheet": load.sheet,
            "loaded_at": load.loaded_at, "loaded_by": load.loaded_by, "jobs": load.jobs, "problems": load.problems or []}


def report(db: Session, month_end: date) -> dict:
    """The full underbilling report for one month-end: schedule, checks, sources."""
    got = export_for(db, month_end)
    if got is None:
        raise ub.ReportError(f"No CMiC export is loaded for {month_end.isoformat()}.")
    exp, load = got
    earlier = [m for m in months(db) if m < month_end]
    prior_month = earlier[-1] if earlier else None
    issued = issued_schedule(db, month_end)
    prior = export_for(db, prior_month) if prior_month else None
    if issued is not None:
        schedule = ub.parse_schedule(issued.csv_text)
    else:
        schedule = ub.schedule_from_exports(exp, month_end.isoformat(), prior[0] if prior else None,
                                            prior_month.isoformat() if prior_month else None)
    rep = ub.build_report(schedule, exp)
    rep["source"] = load_info(load)
    rep["prior"] = load_info(prior[1]) if prior and issued is None else None
    rep["issued"] = {"id": issued.id, "filename": issued.filename, "loaded_at": issued.loaded_at, "loaded_by": issued.loaded_by} if issued else None
    rep["export_problems"] = exp.problems
    rep["jobs_total"] = len(exp.jobs)
    rep["jobs_underbilled"] = sum(1 for j in exp.jobs if j.under > 0)
    return rep


# --------------------------------------------------------------------------- the Excel workbook


def workbook(rep: dict, exp: ub.Export, generated_by: str) -> bytes:
    """The month-end report as an .xlsx: Schedule, Jobs, AP by category, Data check, About."""
    from .xlsx import write_workbook  # noqa: PLC0415

    periods = rep["periods"]
    sched = [["Rank", "Section", "Job", "Name", "Project executive", "Area manager", *[f"Underbilled {p}" for p in periods],
              "Change", "Note", "Share of total", "Billed to date %"]]
    bold = set()
    for s in rep["sections"]:
        for ln in s["lines"]:
            note = "New" if ln.get("is_new") else "Cleared" if ln.get("is_cleared") else ""
            sched.append([ln.get("rank"), s["title"], ln["code"], ln["name"], ln["px"], ln["am"], *ln["amounts"], ln.get("change"), note,
                          ln.get("share"), (ln["billed_pct"] / 100) if ln.get("billed_pct") is not None else None])
        sched.append([None, s["title"], "", "Subtotal", "", "", *s["subtotal"], None, "", None, None])
        bold.add(len(sched) - 1)
    sched.append([None, "", "", "Total", "", "", *rep["total"], None, "", None, None])
    bold.add(len(sched) - 1)
    n = len(periods)
    sched_fmt = ["int", "text", "text", "text", "text", "text", *["money"] * n, "money", "text", "pct", "pct"]

    jobs = [["Job", "Name", "BU", "Project executive", "Start", "Contract", "Cost to date", "Billed to date", "Underbilled (E1)",
             "Cash position (E3)", "Cash position % (E7)", "AR paid", "AR outstanding", "AP paid", "AP outstanding", "Checks not met"]]
    for j in sorted(exp.jobs, key=lambda x: -x.under):
        jobs.append([j.code, j.name, j.bu, j.px, date.fromisoformat(j.start_date) if j.start_date else None, j.contract / 100, j.cost / 100,
                     j.billed / 100, j.under / 100, j.cash / 100, j.cash_pct, j.ar_paid / 100, j.ar_out / 100, j.ap_paid / 100,
                     j.ap_out / 100, ", ".join(k for k, ok in j.checks.items() if not ok)])
    jobs_fmt = ["text", "text", "text", "text", "date", *["cents"] * 5, "pct", *["cents"] * 4, "text"]

    cats = [c[0] for c in ub.CATEGORIES]
    ap = [["Job", "Name", *[ub.CATEGORY_BY_ID[c]["label"] for c in cats], "Total AP paid"]]
    for j in sorted(exp.jobs, key=lambda x: x.code):
        by = {r["id"]: r["ap_paid"] for r in ub.ap_by_category(j)["rows"]}
        ap.append([j.code, j.name, *[by.get(c, 0) / 100 for c in cats], sum(by.values()) / 100])

    checks = [["Rule", "What it checks", "Formula", "Rows checked", "Rows that failed", "Examples"]]
    for c in rep["checks"] or []:
        checks.append([c["id"], c["title"], c["formula"], c["total"], c["failed"], ", ".join(c["examples"])])

    src = rep.get("source") or {}
    about = [["Item", "Value"], ["Report", "Adjusted Underbillings schedule (BGI rules, docs/RULES.md)"], ["Month-end", rep["as_of"]],
             ["CMiC export", f"{src.get('filename', '')} ({src.get('source', '')})"], ["Loaded by", src.get("loaded_by", "")],
             ["Last month from", (rep.get("prior") or {}).get("filename") or ("Issued schedule" if rep.get("issued") else "—")],
             ["Generated by", generated_by], ["Generated", utcnow().isoformat()],
             ["Note", "Every figure is read from the CMiC export or produced by a fixed formula. Nothing is estimated."]]
    return write_workbook([
        {"name": "Schedule", "rows": sched, "formats": sched_fmt, "bold_rows": bold, "widths": [7, 22, 10, 36, 20, 18, *[16] * n, 14, 9, 10, 10]},
        {"name": "Jobs", "rows": jobs, "formats": jobs_fmt, "widths": [10, 36, 6, 20, 11, *[15] * 5, 12, *[15] * 4, 18]},
        {"name": "AP by category", "rows": ap, "formats": ["text", "text", *["cents"] * (len(cats) + 1)], "widths": [10, 36, *[14] * (len(cats) + 1)]},
        {"name": "Data check", "rows": checks, "formats": ["text", "text", "text", "int", "int", "text"], "widths": [7, 52, 60, 12, 14, 40]},
        {"name": "About", "rows": about, "filter": False, "widths": [18, 90]},
    ])


# --------------------------------------------------------------------------- one job, every page


def job_detail(db: Session, code: str, month_end: date) -> dict | None:
    """Everything about one job for one month-end: figures, every formula worked out, AP by category,
    sub-jobs, and its underbilling month by month. Shared by Underbilling, CMiC Data and My CMiC Jobs."""
    got = export_for(db, month_end)
    j = got[0].by_code.get(code) if got else None
    if j is None:
        return None
    history = []
    for r in db.exec(select(CmicJobRecord).where(CmicJobRecord.job_code == code).order_by(CmicJobRecord.as_of)).all():
        load = db.get(CmicExportLoad, r.load_id)
        if load and load.active:
            history.append({"as_of": r.as_of, "under": r.underbilled_cents})
    fields = {k: v for k, v in j.as_dict().items() if k not in ("subs", "checks")}
    return {"as_of": month_end, "job": fields, "checks": j.checks, "worked": ub.worked(j), "ap": ub.ap_by_category(j),
            "subs": j.subs, "history": history}


# --------------------------------------------------------------------------- the CMiC Data table

AP_GROUPS = ["GC", "GR", "TRADES", "INS"]  # the four categories finance asked for; the rest are "Other"


def bands(j: ub.Job) -> tuple[str, str]:
    """(underbilling band, contract size band) - the buckets the CMiC Data filters offer."""
    u = j.under
    under = ("Overbilled" if u < 0 else "Even" if u == 0 else "Under $10K" if u < 10_000_00 else "$10K-$100K" if u < 100_000_00
             else "$100K-$1M" if u < 1_000_000_00 else "$1M+")
    c = j.contract
    size = ("No contract value" if c <= 0 else "Under $1M" if c < 1_000_000_00 else "$1M-$5M" if c < 5_000_000_00
            else "$5M-$20M" if c < 20_000_000_00 else "$20M+")
    return under, size


def job_rows(db: Session, month_end: date) -> list[dict]:
    """One flat row per job for a month-end: every CMiC figure plus what AjaxOS works out from them."""
    got = export_for(db, month_end)
    if got is None:
        return []
    exp, _ = got
    earlier = [m for m in months(db) if m < month_end]
    prior = export_for(db, earlier[-1]) if earlier else None
    rows = []
    for j in exp.jobs:
        ap = {r["id"]: r for r in ub.ap_by_category(j)["rows"]}
        under_band, size_band = bands(j)
        before = prior[0].by_code.get(j.code) if prior else None
        rows.append({
            "code": j.code, "name": j.name, "bu": j.bu, "px": j.px, "region": j.rd, "area_manager": j.rd2,
            "ar_status": j.ar_status, "position": j.position or ("Underbilled" if j.under > 0 else "Overbilled" if j.under < 0 else "Even"),
            "start_date": j.start_date, "status": "Not started" if j.start_date and j.start_date > month_end.isoformat() else "In process",
            "contract": j.contract, "cost": j.cost, "billed": j.billed, "under": j.under, "net_bill": j.net_bill,
            "ar_paid": j.ar_paid, "ar_out": j.ar_out, "ap_paid": j.ap_paid, "ap_out": j.ap_out, "ap_open": j.ap_open,
            "cash": j.cash, "cash_pct": j.cash_pct,
            "pct_billed": j.billed / j.contract if j.contract > 0 else None, "pct_cost": j.cost / j.contract if j.contract > 0 else None,
            "ap_gc": ap.get("GC", {}).get("ap_paid", 0), "ap_gr": ap.get("GR", {}).get("ap_paid", 0),
            "ap_trades": ap.get("TRADES", {}).get("ap_paid", 0), "ap_ins": ap.get("INS", {}).get("ap_paid", 0),
            "ap_other": sum(r["ap_paid"] for k, r in ap.items() if k not in AP_GROUPS),
            "under_band": under_band, "size_band": size_band, "sub_count": len(j.subs),
            "failed": [k for k, ok in j.checks.items() if not ok],
            "under_prior": before.under if before else None, "under_change": (j.under - before.under) if before else None,
            "last_ar_post": j.last_ar_post, "last_bill_post": j.last_bill_post,
        })
    return rows
