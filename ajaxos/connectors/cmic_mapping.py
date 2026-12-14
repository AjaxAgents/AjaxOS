"""The CMiC field map: which BigQuery column fills which AjaxOS field.

ELI5: the CMiC data mart and AjaxOS describe the same things (a job, a cost code, a month-end
billing position) with different column names. This file reads a small JSON "dictionary"
that says, for example, "AjaxOS's contract value is the CONTRACT_AMT column of DIM_PROJECT",
checks it against the real tables, and turns BigQuery rows into AjaxOS values (dollars become
whole cents, timestamps become dates). Nothing here talks to Google; connectors/cmic.py does.

The map lives on the server (AJAXOS_BIGQUERY_MAP, default data/bigquery_map.json), not in this
public repository. docs/bigquery_map.example.json shows the shape.

Map shape, per kind of record:
    "budget": {
        "table": "FACT_JOB_COST",            # the BigQuery table
        "job_column": "JOB_CODE",            # the column holding the CMiC job code
        "where": {"COMPANY_CODE": "AJX"},    # optional exact-match filters
        "money_unit": "dollars",             # or "cents"
        "fields": {"cost_code": "COST_CODE", "original_cents": "ORIG_BUDGET", ...}
    }
Rows that share a key (e.g. several cost types under one cost code) are added together.
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from ..models import BillingPeriod, BudgetLine, ChangeOrder, Project
from .bigquery import _IDENT


@dataclass(frozen=True)
class Kind:
    """One kind of record the map can fill: its AjaxOS table, the fields it may set, and its key."""

    model: type
    label: str
    fields: tuple[str, ...]
    key: tuple[str, ...] = ()  # fields that identify one record within a job (empty = the job itself)


KINDS: dict[str, Kind] = {
    "projects": Kind(Project, "Project details", (
        "name", "client", "address", "city", "state", "stage", "contract_value_cents", "start_date",
        "contract_completion", "project_manager", "superintendent", "project_executive")),
    "budget": Kind(BudgetLine, "Budget by cost code", (
        "cost_code", "description", "category", "original_cents", "approved_changes_cents", "committed_cents",
        "cost_to_date_cents", "projected_cents"), key=("cost_code",)),
    "change_orders": Kind(ChangeOrder, "Owner change orders", (
        "number", "title", "status", "amount_cents", "schedule_days", "created", "approved", "reason"), key=("number",)),
    "billing": Kind(BillingPeriod, "Month-end billing and cash", (
        "period_end", "contract_value_cents", "cost_to_date_cents", "billed_to_date_cents", "ar_paid_cents",
        "ar_outstanding_cents", "ap_paid_voucher_cents", "ap_paid_non_voucher_cents", "ap_outstanding_cents"), key=("period_end",)),
}

DATE_FIELDS = {"start_date", "contract_completion", "created", "approved", "period_end"}
INT_FIELDS = {"schedule_days"}


def field_type(name: str) -> str:
    """money, date, int or text - decided by the AjaxOS field name (money fields end in _cents)."""
    if name.endswith("_cents"):
        return "money"
    if name in DATE_FIELDS:
        return "date"
    if name in INT_FIELDS:
        return "int"
    return "text"


@dataclass(frozen=True)
class Entry:
    """One line of the CMiC field map: which kind of record, which BigQuery table, which column holds the job number,
    which column feeds each AjaxOS field, any fixed filters, and whether money is in dollars or cents."""
    kind: str
    table: str
    job_column: str
    fields: dict[str, str]  # AjaxOS field -> BigQuery column
    where: dict[str, Any]
    money_unit: str = "dollars"

    @property
    def columns(self) -> list[str]:
        """Every column to read, each once, in a stable order."""
        return list(dict.fromkeys(self.fields.values()))


def parse(raw: dict) -> tuple[dict[str, Entry], list[str]]:
    """Turn the JSON map into entries, plus a list of plain-English problems (empty = fine)."""
    entries: dict[str, Entry] = {}
    problems: list[str] = []
    for kind, spec in raw.items():
        if kind.startswith("_"):
            continue  # comments
        k = KINDS.get(kind)
        if k is None:
            problems.append(f"'{kind}' is not something AjaxOS can fill (use: {', '.join(KINDS)}).")
            continue
        if not isinstance(spec, dict):
            problems.append(f"{kind}: expected an object.")
            continue
        table, job_col = spec.get("table", ""), spec.get("job_column", "")
        fields = spec.get("fields") or {}
        where = spec.get("where") or {}
        unit = spec.get("money_unit", "dollars")
        for label, name in (("table", table), ("job_column", job_col), *((f"where {c}", c) for c in where),
                            *((f"fields.{f}", c) for f, c in fields.items())):
            if not isinstance(name, str) or not _IDENT.match(name):
                problems.append(f"{kind}: {label} '{name}' is not a plain BigQuery name.")
        unknown = [f for f in fields if f not in k.fields]
        if unknown:
            problems.append(f"{kind}: AjaxOS has no field {', '.join(unknown)} here (allowed: {', '.join(k.fields)}).")
        missing_key = [f for f in k.key if f not in fields]
        if missing_key:
            problems.append(f"{kind}: map {', '.join(missing_key)} so each record can be told apart.")
        if not fields:
            problems.append(f"{kind}: no fields mapped.")
        if unit not in ("dollars", "cents"):
            problems.append(f"{kind}: money_unit must be 'dollars' or 'cents'.")
        if any(not isinstance(v, (str, int, float, bool)) for v in where.values()):
            problems.append(f"{kind}: where values must be plain text or numbers.")
        entries[kind] = Entry(kind, table, job_col, {f: c for f, c in fields.items() if f in k.fields}, dict(where), unit)
    return entries, problems


def load(path: str | Path) -> tuple[dict[str, Entry] | None, list[str]]:
    """Read the map file. (None, [why]) when there isn't a usable one yet."""
    p = Path(path)
    if not p.exists():
        return None, [f"No field map yet ({p.name}). Copy docs/bigquery_map.example.json and fill in the CMiC column names."]
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        return None, [f"The field map isn't valid JSON: {exc}"]
    if not isinstance(raw, dict):
        return None, ["The field map must be a JSON object."]
    entries, problems = parse(raw)
    return entries, problems


def check_columns(entries: dict[str, Entry], schemas: dict[str, set[str]]) -> list[str]:
    """Problems where the map names a table or column that isn't in BigQuery."""
    problems = []
    for e in entries.values():
        cols = schemas.get(e.table)
        if cols is None:
            problems.append(f"{e.kind}: table {e.table} wasn't found in the dataset.")
            continue
        absent = [c for c in [e.job_column, *e.where, *e.columns] if c not in cols]
        if absent:
            problems.append(f"{e.kind}: {e.table} has no column {', '.join(dict.fromkeys(absent))}.")
    return problems


# --------------------------------------------------------------------------- converting values


def to_cents(value: Any, unit: str) -> int:
    """A money amount as whole cents, rounded half-up (never via floating point)."""
    if value is None or value == "":
        return 0
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value).replace(",", "").replace("$", "").strip())
    except InvalidOperation as exc:
        raise ValueError(f"'{value}' is not an amount") from exc
    if unit == "dollars":
        amount *= 100
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_date(value: Any) -> dt.date | None:
    """Read a date from whatever BigQuery hands back (a date, a timestamp, or text like 2026-11-30 or 11/30/2026). Blank
    stays blank."""
    if value in (None, ""):
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    text = str(value).strip()
    try:
        return dt.date.fromisoformat(text[:10])
    except ValueError:
        pass
    for fmt in ("%m/%d/%Y", "%Y%m%d"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"'{value}' is not a date")


def convert(entry: Entry, row: dict[str, Any]) -> dict[str, Any]:
    """One BigQuery row -> {AjaxOS field: value}."""
    out: dict[str, Any] = {}
    for f, col in entry.fields.items():
        v = row.get(col)
        kind = field_type(f)
        if kind == "money":
            out[f] = to_cents(v, entry.money_unit)
        elif kind == "date":
            out[f] = to_date(v)
        elif kind == "int":
            out[f] = int(Decimal(str(v))) if v not in (None, "") else 0
        else:
            out[f] = "" if v is None else str(v).strip()
    return out


def combine(entry: Entry, rows: list[dict[str, Any]]) -> dict[tuple, dict[str, Any]]:
    """Group converted rows by the record key, adding up money and whole numbers within a key."""
    key_fields = KINDS[entry.kind].key
    grouped: dict[tuple, dict[str, Any]] = {}
    for raw in rows:
        rec = convert(entry, raw)
        key = tuple(rec.get(k) for k in key_fields)
        if any(k in (None, "") for k in key):
            continue  # a row without its key can't be placed
        if key not in grouped:
            grouped[key] = rec
            continue
        have = grouped[key]
        for f, v in rec.items():
            if field_type(f) in ("money", "int") and f not in key_fields:
                have[f] = (have.get(f) or 0) + (v or 0)
            elif have.get(f) in (None, "") and v not in (None, ""):
                have[f] = v
    return grouped
