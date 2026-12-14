"""CMiC connector: job cost, change orders and month-end billing/cash, read from Ajax's BigQuery data mart.

ELI5: CMiC is Ajax's accounting system - the official record of what a job is worth, what it
has cost and what has been billed and paid. Ajax already copies CMiC into a Google BigQuery
"data mart", so AjaxOS reads it from there instead of from CMiC itself. Reading only:
connectors/bigquery.py holds the four locks that stop AjaxOS from ever changing that data.

How a sync works, for one project:
1. Find the project's CMiC job code (Project.cmic_job_code).
2. For each kind of record in the field map (connectors/cmic_mapping.py) - project details,
   budget by cost code, change orders, month-end billing - read the matching rows.
   ALL reads finish before anything is saved, so a failed read leaves AjaxOS untouched.
3. Save: update the project's details, and replace that project's CMiC budget, change order
   and billing rows with what CMiC says now (matched by source_id, so nothing is doubled).

The finance formulas that use this data (underbilling, status report checks) are in services/.
"""
from __future__ import annotations

from sqlmodel import Session, select

from ..config import settings
from ..models import Project, utcnow
from ..services import underbilling_report as ub
from . import cmic_mapping
from .base import Connector, SyncResult
from .bigquery import BigQueryError, shared

REQUIRED_DEFAULTS = {"description": "", "title": ""}  # text fields a new row must have even if unmapped


class CMiCConnector(Connector):
    """The CMiC connection. CMiC's data lives in a BigQuery data mart, so this reads it through the read-only BigQuery
    client and the CMiC field map."""
    key = "cmic"
    label = "CMiC (BigQuery)"
    vendor_docs = "https://docs.cloud.google.com/bigquery/docs/reference/rest"
    feeds = ("budget", "change_orders", "billing", "underbilling", "status_report")
    env_vars = ("AJAXOS_BIGQUERY_PROJECT", "AJAXOS_BIGQUERY_DATASET", "GOOGLE_APPLICATION_CREDENTIALS", "AJAXOS_BIGQUERY_MAP")

    def is_configured(self) -> bool:
        """Is BigQuery set up (project, dataset, credentials)?"""
        return shared().is_configured()

    def field_map(self) -> tuple[dict | None, list[str]]:
        """The CMiC field map: which BigQuery table and column holds each AjaxOS figure, plus any problems with the map
        file."""
        return cmic_mapping.load(settings.bigquery_map_file)

    def mapped_tables(self) -> list[str] | None:
        """The BigQuery tables the field map uses (names only)."""
        entries, _ = self.field_map()
        return sorted({e.table for e in entries.values()}) if entries else None

    def test_connection(self) -> SyncResult:
        """Run the read-only checks (BQ-1..BQ-5) on the tables the map uses (or every table)."""
        if not self.is_configured():
            return SyncResult(False, f"{self.label} is not configured. Set {', '.join(self.env_vars[:3])}.")
        try:
            report = shared().check(self.mapped_tables())
        except BigQueryError as exc:
            return SyncResult(False, str(exc))
        except Exception as exc:  # Google errors carry useful text (wrong project, no access...)
            return SyncResult(False, f"BigQuery said: {exc}")
        if report.ok:
            return SyncResult(True, f"All read-only checks passed for {len(report.tables)} tables (as {report.identity}).")
        failed = [f"{c.id}: {c.detail}" for c in report.checks if not c.ok]
        return SyncResult(False, "Not safe to read yet. " + " ".join(failed))

    def sync_project(self, db: Session, project: Project) -> SyncResult:
        """Copy one project's CMiC figures (budget, change orders, billing months) in from BigQuery using the field map:
        read-only queries, filtered to this job, matched by (source, source_id)."""
        job = (project.cmic_job_code or "").strip()
        if not job:
            return SyncResult(False, f"{project.number} has no CMiC job code yet.")
        entries, problems = self.field_map()
        if entries is None or problems:
            return SyncResult(False, " ".join(problems))
        bq = shared()

        # 1. Read everything first. Any failure here returns before a single row is saved.
        fetched: dict[str, list[dict]] = {}
        for kind, e in entries.items():
            columns = list(dict.fromkeys([e.job_column, *e.columns]))
            fetched[kind] = bq.select(e.table, columns, {e.job_column: job, **e.where})
            if kind == "projects" and not fetched[kind]:
                return SyncResult(False, f"CMiC has no job {job} in {e.table}.")

        # 2. Save.
        now = utcnow()
        counts: dict[str, int] = {}
        for kind, e in entries.items():
            rows = fetched[kind]
            if kind == "projects":
                for f, v in cmic_mapping.convert(e, rows[0]).items():
                    setattr(project, f, v)
                project.synced_at = now
                db.add(project)
                counts["project"] = 1
                continue
            model = cmic_mapping.KINDS[kind].model
            existing = {r.source_id: r for r in db.exec(select(model).where(model.project_id == project.id, model.source == "cmic")).all()}
            seen = set()
            for key, rec in cmic_mapping.combine(e, rows).items():
                sid = job + "|" + "|".join(str(k) for k in key)
                obj = existing.get(sid)
                if obj is None:
                    defaults = {k: v for k, v in REQUIRED_DEFAULTS.items() if k in model.model_fields and k not in rec}
                    obj = model(project_id=project.id, source="cmic", source_id=sid, **defaults, **rec)
                else:
                    for f, v in rec.items():
                        setattr(obj, f, v)
                obj.synced_at = now
                db.add(obj)
                seen.add(sid)
            for sid, obj in existing.items():  # gone from CMiC (or demo rows) -> gone from AjaxOS
                if sid not in seen:
                    db.delete(obj)
            counts[kind] = len(seen)
        db.commit()
        return SyncResult(True, f"Read {sum(counts.values())} records for job {job} from CMiC (BigQuery).", counts)

    def read_underbilling_report(self) -> tuple[list[dict], list[str], str]:
        """Every job's row of CMiC's month-end UNDERBILLING_CASHPOSITION report, straight from BigQuery.

        The columns are the ones BGI reads from the Excel export of the same report, so the
        figures are identical whichever way they arrive. Read-only, through connectors/bigquery.py.
        Returns (rows, columns, table).
        """
        bq = shared()
        table = settings.bigquery_underbilling_table
        available = {c["name"] for c in bq.schema(table)}
        missing = [c for c in ub.REQUIRED_COLUMNS if c not in available]
        if missing:
            raise BigQueryError(f"{table} doesn't have the column{'s' if len(missing) > 1 else ''} {', '.join(missing)}. "
                                "Set AJAXOS_BIGQUERY_UNDERBILLING_TABLE to the table that holds the underbilling report.")
        columns = [c for c in ub.REQUIRED_COLUMNS + ub.OPTIONAL_COLUMNS if c in available]
        return bq.select(table, columns, {}), columns, table

