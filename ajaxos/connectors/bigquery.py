"""Google BigQuery, read-only: how AjaxOS reads Ajax's CMiC data mart without being able to change it.

ELI5: BigQuery is Google's big warehouse of tables. Ajax copies its CMiC accounting data into
one of those warehouses (a "data mart"). AjaxOS only ever needs to LOOK at that data, so this
file gives it a pair of glasses, not a pen. Four separate locks make sure it stays that way,
and AjaxOS refuses to read anything until it has checked every lock (the BQ-1..BQ-5 checks):

1. The sign-in itself is read-only (BQ-1). AjaxOS asks Google for a "View your data in
   BigQuery" pass (the `bigquery.readonly` scope). Google refuses any change made with that
   pass, whatever the account behind it is allowed to do.
2. Only a service account (or Workload Identity Federation) is accepted (BQ-2), because a
   personal sign-in can't be limited to read-only: it would carry the person's full rights.
3. The account itself must not be able to change the tables (BQ-3, BQ-4). AjaxOS asks Google
   which permissions the account holds on each table it will read, and refuses to run if any
   of them could change data. So even a stolen key file can't be used to edit CMiC data.
4. AjaxOS never sends SQL that anyone typed. It builds SELECT statements itself from checked
   table and column names, passes values as parameters, and a final guard rejects anything
   that is not a single SELECT before it leaves the building. Every query is capped (BQ-5) so
   a mistake can't run up a large BigQuery bill.

Only five client calls are used anywhere: list_tables, get_table, list_rows (reading a table
page by page), query (SELECT only) and test_iam_permissions. tests/test_bigquery.py fails the
build if this file ever calls anything else on the client.

The Google library is imported only when BigQuery is actually used, so the rest of AjaxOS
(and the browser preview, which can't reach Google) runs without it.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Iterable

from ..config import settings

READ_ONLY_SCOPE = "https://www.googleapis.com/auth/bigquery.readonly"

# What AjaxOS needs on each table, and what it must NOT have (any of these could change data).
READ_PERMISSIONS = ("bigquery.tables.get", "bigquery.tables.getData")
WRITE_PERMISSIONS = (
    "bigquery.tables.update",
    "bigquery.tables.updateData",
    "bigquery.tables.delete",
    "bigquery.tables.setIamPolicy",
    "bigquery.tables.setCategory",
    "bigquery.tables.createSnapshot",
    "bigquery.tables.restoreSnapshot",
)

# Names must look like plain BigQuery identifiers before they are put into SQL.
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,299}$")
_PROJECT_ID = re.compile(r"^[a-z][a-z0-9-]{4,61}[a-z0-9]$")
# Statements that change something. None may appear in what we send (outside quoted names).
_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|TRUNCATE|CREATE|DROP|ALTER|REPLACE|GRANT|REVOKE|CALL|EXECUTE|EXPORT|LOAD|"
    r"DECLARE|SET|BEGIN|COMMIT|ROLLBACK|ASSERT|RAISE|UNDROP)\b",
    re.IGNORECASE,
)
CHECKS = {  # the read-only checks, in the order they're shown
    "BQ-1": "Sign-in is limited to viewing BigQuery data",
    "BQ-2": "Signed in as a service account, not a person",
    "BQ-3": "The account can read the tables AjaxOS uses",
    "BQ-4": "The account can't change any of those tables",
    "BQ-5": "Every query is capped",
}
CHECK_TTL_SECONDS = 6 * 3600  # re-check the locks at least every six hours
MAX_ROWS = 50_000  # a single read never pulls more rows than this


class BigQueryError(RuntimeError):
    """Something went wrong talking to BigQuery; the message is safe to show an admin."""


class UnsafeConnection(BigQueryError):
    """The connection failed a read-only check, so AjaxOS refuses to read through it."""


# --------------------------------------------------------------------------- SQL guards


def ident(name: str) -> str:
    """A column or table name, checked and wrapped in backticks. Anything odd is refused."""
    if not isinstance(name, str) or not _IDENT.match(name):
        raise BigQueryError(f"'{name}' is not a plain BigQuery name (letters, digits and _ only).")
    return f"`{name}`"


def table_path(project: str, dataset: str, table: str) -> str:
    """`project.dataset.table`, with every part checked."""
    if not _PROJECT_ID.match(project or ""):
        raise BigQueryError(f"'{project}' is not a valid Google Cloud project id.")
    ident(dataset)
    ident(table)
    return f"`{project}.{dataset}.{table}`"


def assert_select_only(sql: str) -> str:
    """The last guard before a query leaves AjaxOS: one SELECT statement and nothing else.

    Quoted names are blanked out first so a column called `UPDATE_DATE` can't trip the check,
    then the statement must start with SELECT (or WITH), hold no semicolon, no comments and
    none of the statement words that change data.
    """
    body = re.sub(r"`[^`]*`", "``", sql)
    if "'" in body or '"' in body:
        raise UnsafeConnection("Queries may not contain text values; values go in as parameters.")
    if ";" in body or "--" in body or "/*" in body or "#" in body:
        raise UnsafeConnection("Queries must be a single statement without comments.")
    if not re.match(r"^\s*(SELECT|WITH)\b", body, re.IGNORECASE):
        raise UnsafeConnection("Only SELECT queries may be sent to BigQuery.")
    bad = _FORBIDDEN.search(body)
    if bad:
        raise UnsafeConnection(f"Refused a query containing '{bad.group(1).upper()}': AjaxOS only reads.")
    return sql


def build_select(project: str, dataset: str, table: str, columns: Iterable[str], where: dict[str, str], limit: int) -> str:
    """SELECT `a`, `b` FROM `p.d.t` WHERE `x` = @w0 AND ... LIMIT n  (values bound as @w0, @w1...)."""
    cols = [ident(c) for c in columns]
    if not cols:
        raise BigQueryError("Nothing to select.")
    sql = f"SELECT {', '.join(cols)} FROM {table_path(project, dataset, table)}"
    if where:
        sql += " WHERE " + " AND ".join(f"{ident(c)} = @w{i}" for i, c in enumerate(where))
    sql += f" LIMIT {int(limit)}"
    return assert_select_only(sql)


# --------------------------------------------------------------------------- values


def plain(value: Any) -> Any:
    """A BigQuery value as something JSON can carry (for previews and the API)."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, bytes):
        return f"<{len(value)} bytes>"
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    return value


# BigQuery column type -> the parameter type used when filtering on that column.
_PARAM_TYPES = {"STRING": "STRING", "INTEGER": "INT64", "INT64": "INT64", "NUMERIC": "NUMERIC",
                "BIGNUMERIC": "BIGNUMERIC", "FLOAT": "FLOAT64", "FLOAT64": "FLOAT64", "DATE": "DATE", "BOOLEAN": "BOOL", "BOOL": "BOOL"}


def _param_value(kind: str, value: Any) -> Any:
    """Turn a query parameter into the exact type BigQuery expects (whole number, exact decimal, decimal, date...), so
    values are always sent as parameters, never pasted into SQL."""
    if kind == "INT64":
        return int(value)
    if kind in ("NUMERIC", "BIGNUMERIC"):
        return Decimal(str(value))
    if kind == "FLOAT64":
        return float(value)
    if kind == "DATE":
        return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))
    if kind == "BOOL":
        return str(value).lower() in ("1", "true", "yes")
    return str(value)


# --------------------------------------------------------------------------- credentials


def _bigquery():
    """The Google library, imported only when needed."""
    try:
        from google.cloud import bigquery  # noqa: PLC0415
    except ImportError as exc:  # the browser preview, or a server without the package
        raise BigQueryError("The google-cloud-bigquery package is not installed on this server "
                            "(pip install google-cloud-bigquery).") from exc
    return bigquery


def load_read_only_credentials():
    """Load the service account from the server settings, limited to the read-only scope (BQ-1, BQ-2).

    Personal Google sign-ins (gcloud user credentials) are refused: Google ignores a requested
    scope for those, so they would carry the person's full rights.
    """
    try:
        from google.auth import external_account  # noqa: PLC0415
        from google.oauth2 import service_account  # noqa: PLC0415
    except ImportError as exc:
        raise BigQueryError("The google-auth package is not installed on this server.") from exc

    if settings.bigquery_credentials_json:
        try:
            info = json.loads(settings.bigquery_credentials_json)
        except ValueError as exc:
            raise BigQueryError("AJAXOS_BIGQUERY_CREDENTIALS_JSON is not valid JSON.") from exc
    elif settings.bigquery_credentials_file:
        try:
            with open(settings.bigquery_credentials_file, encoding="utf-8") as fh:
                info = json.load(fh)
        except (OSError, ValueError) as exc:
            raise BigQueryError("Couldn't read the key file named in GOOGLE_APPLICATION_CREDENTIALS.") from exc
    else:
        raise BigQueryError("No service account configured (GOOGLE_APPLICATION_CREDENTIALS).")

    kind = info.get("type")
    if kind == "service_account":
        creds = service_account.Credentials.from_service_account_info(info, scopes=[READ_ONLY_SCOPE])
    elif kind == "external_account":  # Workload Identity Federation (no key file at all)
        from google.auth import identity_pool  # noqa: PLC0415

        creds = identity_pool.Credentials.from_info(info, scopes=[READ_ONLY_SCOPE])
        if not isinstance(creds, external_account.Credentials):
            raise UnsafeConnection("Unsupported external account configuration.")
    else:
        raise UnsafeConnection(f"Only a service account can be used (this key is '{kind}'). Personal sign-ins "
                               "can't be limited to read-only.")
    return creds


def credential_scopes(creds) -> list[str]:
    """Which permissions ('scopes') a set of Google credentials asks for - used to prove they are read-only."""
    return list(getattr(creds, "scopes", None) or getattr(creds, "_scopes", None) or [])


def is_service_identity(creds) -> bool:
    """True for a service account or Workload Identity Federation; False for a person's sign-in."""
    try:
        from google.auth import external_account  # noqa: PLC0415
        from google.oauth2 import service_account  # noqa: PLC0415
    except ImportError:
        return False
    return isinstance(creds, (service_account.Credentials, external_account.Credentials))


# --------------------------------------------------------------------------- the client


@dataclass
class Check:
    """One read-only check (BQ-1..BQ-5): pass/fail and the evidence."""

    id: str
    label: str
    ok: bool
    detail: str


@dataclass
class SafetyReport:
    """The result of the read-only safety check: passed or not, when, which account, each check's verdict, and the tables
    it looked at."""
    ok: bool
    checked_at: float
    identity: str
    checks: list[Check] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        """The safety report as plain data for the BigQuery settings page."""
        return {"ok": self.ok, "checked_at": dt.datetime.fromtimestamp(self.checked_at, dt.UTC).isoformat(),
                "identity": self.identity, "checks": [c.__dict__ for c in self.checks], "tables": self.tables}


class ReadOnlyBigQuery:
    """The only door AjaxOS has into BigQuery. Every read goes through `_require_safe()` first."""

    def __init__(self, project: str | None = None, dataset: str | None = None, location: str | None = None,
                 max_gb: float | None = None, client_factory: Callable[[], Any] | None = None):
        """Remember which project, dataset, region and query-size cap to use (from settings unless given), and how to
        make the Google client. Nothing connects yet."""
        self.project = project if project is not None else settings.bigquery_project
        self.dataset = dataset if dataset is not None else settings.bigquery_dataset
        self.location = location if location is not None else settings.bigquery_location
        self.max_gb = max_gb if max_gb is not None else settings.bigquery_max_gb
        self._factory = client_factory or self._real_client
        self._client_obj = None
        self._report: SafetyReport | None = None

    # ---- setup ----------------------------------------------------------------------------

    def is_configured(self) -> bool:
        """Is everything needed set: a project, a dataset and service-account credentials?"""
        return bool(self.project and self.dataset and (settings.bigquery_credentials_file or settings.bigquery_credentials_json))

    def _real_client(self):
        """Make the real Google client with read-only credentials and the read-only scope, and refuse if the library
        tries to widen that scope (lock BQ-1)."""
        bigquery = _bigquery()
        creds = load_read_only_credentials()
        client = bigquery.Client(project=self.project, credentials=creds, location=self.location or None,
                                 client_options={"scopes": [READ_ONLY_SCOPE]})
        if credential_scopes(client._credentials) != [READ_ONLY_SCOPE]:  # never let the library widen it
            raise UnsafeConnection("The BigQuery client is not limited to the read-only scope.")
        return client

    def client(self):
        """The Google client, made the first time it's needed and then reused."""
        if self._client_obj is None:
            if not (self.project and self.dataset):
                raise BigQueryError("Set AJAXOS_BIGQUERY_PROJECT and AJAXOS_BIGQUERY_DATASET on the server.")
            self._client_obj = self._factory()
        return self._client_obj

    def ref(self, table: str) -> str:
        """project.dataset.table, checked (the form the client's methods take)."""
        table_path(self.project, self.dataset, table)
        return f"{self.project}.{self.dataset}.{table}"

    # ---- the read-only checks ----------------------------------------------------------------

    def check(self, tables: Iterable[str] | None = None) -> SafetyReport:
        """Run BQ-1..BQ-5 and remember the result. `tables` defaults to every table in the dataset."""
        client = self.client()
        creds = getattr(client, "_credentials", None)
        scopes = credential_scopes(creds)
        identity = getattr(creds, "service_account_email", None) or getattr(creds, "_audience", None) or "unknown"
        checks = [
            Check("BQ-1", CHECKS["BQ-1"], scopes == [READ_ONLY_SCOPE],
                  "Scope: " + (", ".join(scopes) or "none")),
            Check("BQ-2", CHECKS["BQ-2"], is_service_identity(creds), f"Identity: {identity}"),
        ]
        names = list(tables) if tables is not None else [t.table_id for t in client.list_tables(f"{self.project}.{self.dataset}")]
        table_rows, unreadable, writable = [], [], []
        for name in names[:100]:
            granted = set(client.test_iam_permissions(self.ref(name), list(READ_PERMISSIONS + WRITE_PERMISSIONS)).get("permissions", []))
            can_write = sorted(granted & set(WRITE_PERMISSIONS))
            can_read = set(READ_PERMISSIONS) <= granted
            table_rows.append({"table": name, "read": can_read, "write": can_write})
            if not can_read:
                unreadable.append(name)
            if can_write:
                writable.append(name)
        checks.append(Check("BQ-3", CHECKS["BQ-3"], bool(names) and not unreadable,
                            f"Can't read: {', '.join(unreadable[:5])}" if unreadable else (f"{len(names)} tables readable." if names else "No tables found.")))
        checks.append(Check("BQ-4", CHECKS["BQ-4"], not writable,
                            f"Could change: {', '.join(writable[:5])}. Ask IT to give this account BigQuery Data Viewer only." if writable
                            else "No update, delete or permission-change rights on any table."))
        checks.append(Check("BQ-5", CHECKS["BQ-5"], 0 < self.max_gb <= 100,
                            f"BigQuery stops any single query that would scan more than {self.max_gb:g} GB."))
        self._report = SafetyReport(all(c.ok for c in checks), time.time(), identity, checks, table_rows)
        return self._report

    def _require_safe(self, table: str) -> None:
        """Refuse to read unless every check passed recently and covered this table."""
        r = self._report
        fresh = r is not None and time.time() - r.checked_at <= CHECK_TTL_SECONDS
        checked = {t["table"] for t in r.tables} if fresh else set()
        if table not in checked:
            r = self.check(sorted(checked | {table}))
        if not r.ok:
            failed = "; ".join(f"{c.id} {c.label}" for c in r.checks if not c.ok)
            raise UnsafeConnection(f"AjaxOS won't read BigQuery until every read-only check passes ({failed}).")

    # ---- reading ---------------------------------------------------------------------------

    def tables(self) -> list[dict]:
        """Every table in the dataset with its size (metadata only, no data)."""
        client = self.client()
        out = []
        for item in client.list_tables(f"{self.project}.{self.dataset}"):
            t = client.get_table(self.ref(item.table_id))
            out.append({"table": item.table_id, "type": getattr(t, "table_type", ""), "rows": getattr(t, "num_rows", None),
                        "bytes": getattr(t, "num_bytes", None), "columns": len(getattr(t, "schema", []) or []),
                        "modified": plain(getattr(t, "modified", None)), "description": getattr(t, "description", "") or ""})
        return out

    def schema(self, table: str) -> list[dict]:
        """A table's columns: name, type, mode, description (metadata only)."""
        t = self.client().get_table(self.ref(table))
        return [{"name": f.name, "type": f.field_type, "mode": getattr(f, "mode", ""), "description": getattr(f, "description", "") or ""}
                for f in t.schema]

    def preview(self, table: str, limit: int = 20) -> dict:
        """The first rows of a table, read page-wise (no query, no BigQuery cost)."""
        self._require_safe(table)
        client = self.client()
        t = client.get_table(self.ref(table))
        fields = list(t.schema)[:40]
        rows = client.list_rows(self.ref(table), selected_fields=fields, max_results=max(1, min(int(limit), 100)))
        return {"columns": [f.name for f in fields], "rows": [[plain(v) for v in dict(r.items()).values()] for r in rows]}

    def select(self, table: str, columns: Iterable[str], where: dict[str, Any] | None = None, limit: int = MAX_ROWS) -> list[dict]:
        """Read `columns` from `table`, filtered by exact matches. Built, guarded and capped here."""
        self._require_safe(table)
        bigquery = self._module()
        client = self.client()
        where = where or {}
        types = {f.name: f.field_type for f in client.get_table(self.ref(table)).schema}
        missing = [c for c in [*columns, *where] if c not in types]
        if missing:
            raise BigQueryError(f"{table} has no column {', '.join(missing)}.")
        sql = build_select(self.project, self.dataset, table, columns, where, min(int(limit), MAX_ROWS) + 1)
        params = []
        for i, (col, value) in enumerate(where.items()):
            kind = _PARAM_TYPES.get(types[col], "STRING")
            params.append(bigquery.ScalarQueryParameter(f"w{i}", kind, _param_value(kind, value)))
        config = bigquery.QueryJobConfig(query_parameters=params, use_legacy_sql=False,
                                         maximum_bytes_billed=int(self.max_gb * 1024**3),
                                         labels={"app": "ajaxos", "access": "read-only"})
        job = client.query(assert_select_only(sql), job_config=config, api_method="QUERY")
        rows = [dict(r.items()) for r in job.result()]
        if len(rows) > MAX_ROWS:
            raise BigQueryError(f"{table} returned more than {MAX_ROWS:,} rows for one job; narrow the mapping.")
        return rows

    def _module(self):
        """Google's BigQuery library (only imported when actually used, so AjaxOS runs without it)."""
        return _bigquery()

    def last_report(self) -> SafetyReport | None:
        """The most recent safety check's result, if one has run."""
        return self._report


# One shared connection per server process (the checks are remembered for six hours).
_shared: ReadOnlyBigQuery | None = None


def shared() -> ReadOnlyBigQuery:
    """The one ReadOnlyBigQuery the whole server shares (so the safety check runs once, not per request)."""
    global _shared
    if _shared is None:
        _shared = ReadOnlyBigQuery()
    return _shared
