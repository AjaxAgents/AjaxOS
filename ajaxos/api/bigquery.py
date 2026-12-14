"""Admin routes for the BigQuery (CMiC data mart) connection: status, read-only checks, schema browser.

ELI5: the window into Ajax's CMiC warehouse, for administrators only. They can see whether the
connection is set up, run the read-only checks (BQ-1..BQ-5), list the tables and their
columns, and look at the first rows of a table. Every route is read-only towards Google;
looking at rows is written to the audit trail because they hold financial data.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..config import settings
from ..connectors import CONNECTORS
from ..connectors import cmic_mapping
from ..connectors.bigquery import CHECKS, BigQueryError, UnsafeConnection, shared
from ..db import get_session
from ..models import User
from ..security import require
from .common import audit

router = APIRouter(prefix="/api/integrations/bigquery", tags=["bigquery"])


def _library_available() -> bool:
    """Is Google's BigQuery library installed on this server? (It's optional; without it the BigQuery page explains how
    to add it.)"""
    try:
        import google.cloud.bigquery  # noqa: F401, PLC0415
    except ImportError:
        return False
    return True


def _call(fn, *args, **kwargs):
    """Run a BigQuery call, turning failures into messages an admin can act on."""
    try:
        return fn(*args, **kwargs)
    except UnsafeConnection as exc:
        raise HTTPException(403, str(exc)) from exc
    except BigQueryError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:  # Google's own errors (no access, wrong project...) carry useful text
        raise HTTPException(502, f"BigQuery said: {exc}") from exc


@router.get("")
def status(user: User = Depends(require("integrations", "admin"))) -> dict:
    """The BigQuery settings page: is it set up, which project/dataset, the last safety check of its credentials, and how
    the CMiC field map lines up."""
    bq = shared()
    entries, problems = cmic_mapping.load(settings.bigquery_map_file)
    report = bq.last_report()
    return {
        "library": _library_available(),
        "configured": bq.is_configured(),
        "project": bq.project, "dataset": bq.dataset, "location": bq.location, "max_gb": bq.max_gb,
        "credentials": "json" if settings.bigquery_credentials_json else ("file" if settings.bigquery_credentials_file else ""),
        "map": {
            "exists": entries is not None, "problems": problems,
            "kinds": [{"kind": k, "label": cmic_mapping.KINDS[k].label, "table": e.table, "job_column": e.job_column,
                       "fields": e.fields} for k, e in (entries or {}).items()],
            "allowed": {k: list(v.fields) for k, v in cmic_mapping.KINDS.items()},
        },
        "report": report.as_dict() if report else None,
        "checks": [{"id": k, "label": v} for k, v in CHECKS.items()],
    }


@router.post("/check")
def run_check(user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> dict:
    """Run BQ-1..BQ-5 now, then check the field map against the real columns."""
    bq = shared()
    tables = CONNECTORS["cmic"].mapped_tables()
    report = _call(bq.check, tables)
    map_problems: list[str] = []
    entries, _ = cmic_mapping.load(settings.bigquery_map_file)
    if entries and report.ok:
        schemas = {}
        for t in {e.table for e in entries.values()}:
            try:
                schemas[t] = {c["name"] for c in bq.schema(t)}
            except Exception:  # missing table: reported by check_columns
                continue
        map_problems = cmic_mapping.check_columns(entries, schemas)
    audit(db, user, "bigquery.check", bq.dataset, None, {"ok": report.ok, "tables": len(report.tables)})
    db.commit()
    return {"report": report.as_dict(), "map_problems": map_problems}


@router.get("/tables")
def tables(user: User = Depends(require("integrations", "admin"))) -> list[dict]:
    """List the tables in the CMiC dataset (names only - no data)."""
    return _call(shared().tables)


@router.get("/tables/{table}")
def table_schema(table: str, user: User = Depends(require("integrations", "admin"))) -> dict:
    """List one table's columns (names and types only), marking which ones the CMiC field map already uses."""
    entries, _ = cmic_mapping.load(settings.bigquery_map_file)
    used = {c: f"{k}.{f}" for k, e in (entries or {}).items() if e.table == table for f, c in e.fields.items()}
    columns = _call(shared().schema, table)
    return {"table": table, "columns": [c | {"mapped_to": used.get(c["name"], "")} for c in columns]}


@router.get("/tables/{table}/preview")
def table_preview(table: str, user: User = Depends(require("integrations", "admin")), db: Session = Depends(get_session)) -> dict:
    """Show the first 20 rows of one table so an admin can check the mapping. Read-only, size-capped, and written to the
    audit trail."""
    out = _call(shared().preview, table, 20)
    audit(db, user, "bigquery.preview", table, None, {"rows": len(out["rows"])})
    db.commit()
    return out
