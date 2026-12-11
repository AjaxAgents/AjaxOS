"""Tests for the read-only BigQuery connection (CMiC data mart).

ELI5: we can't reach Ajax's real BigQuery from a test, so these tests use a pretend BigQuery
that records every call. They prove the four locks hold: the sign-in is read-only, personal
sign-ins are refused, an account that could change data is refused, and only single SELECT
statements ever leave AjaxOS. They also check the field map and a full CMiC sync.
"""
from __future__ import annotations

import ast
import json
import re
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

bigquery_lib = pytest.importorskip("google.cloud.bigquery")
pytest.importorskip("cryptography")

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
from google.oauth2 import service_account  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from ajaxos.connectors import bigquery as bq  # noqa: E402
from ajaxos.connectors import cmic as cmic_module  # noqa: E402
from ajaxos.connectors import cmic_mapping  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROJECT, DATASET = "demo-warehouse-01", "MART_DEMO"  # fictional


def _key_info() -> dict:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    return {"type": "service_account", "project_id": PROJECT, "private_key_id": "test", "private_key": pem,
            "client_email": "ajaxos-reader@demo-warehouse-01.iam.gserviceaccount.com", "client_id": "1",
            "token_uri": "https://oauth2.googleapis.com/token"}


KEY = _key_info()


def creds(scope: str = bq.READ_ONLY_SCOPE):
    return service_account.Credentials.from_service_account_info(KEY, scopes=[scope])


# --------------------------------------------------------------------------- a pretend BigQuery


class FakeClient:
    """Just enough of google.cloud.bigquery.Client, recording every call made on it."""

    def __init__(self, credentials, tables: dict, permissions: set[str]):
        self._credentials = credentials
        self._tables = tables  # name -> {"schema": [(name, type)], "rows": [dict]}
        self._perms = permissions
        self.calls: list[tuple] = []

    def _name(self, ref: str) -> str:
        assert ref.startswith(f"{PROJECT}.{DATASET}.")
        return ref.rsplit(".", 1)[1]

    def list_tables(self, dataset):
        self.calls.append(("list_tables", dataset))
        return [SimpleNamespace(table_id=n) for n in self._tables]

    def get_table(self, ref):
        self.calls.append(("get_table", ref))
        t = self._tables[self._name(ref)]
        schema = [SimpleNamespace(name=n, field_type=ty, mode="NULLABLE", description="") for n, ty in t["schema"]]
        return SimpleNamespace(schema=schema, num_rows=len(t["rows"]), num_bytes=100, table_type="TABLE", modified=None, description="")

    def list_rows(self, ref, selected_fields=None, max_results=None):
        self.calls.append(("list_rows", ref))
        names = [f.name for f in selected_fields]
        return [SimpleNamespace(items=lambda r=r: [(n, r.get(n)) for n in names]) for r in self._tables[self._name(ref)]["rows"][:max_results]]

    def query(self, sql, job_config=None, api_method=None):
        self.calls.append(("query", sql, job_config, api_method))
        table = re.search(r"FROM `[^`]+\.([A-Za-z0-9_]+)`", sql).group(1)
        cols = re.findall(r"`([A-Za-z0-9_]+)`", sql.split(" FROM ")[0])
        params = {p.name: p.value for p in job_config.query_parameters}
        conds = {c: params[f"w{i}"] for c, i in re.findall(r"`([A-Za-z0-9_]+)` = @w(\d+)", sql)}
        rows = [r for r in self._tables[table]["rows"] if all(str(r.get(c)) == str(v) for c, v in conds.items())]
        out = [SimpleNamespace(items=lambda r=r: [(c, r.get(c)) for c in cols]) for r in rows]
        return SimpleNamespace(result=lambda: out)

    def test_iam_permissions(self, ref, permissions):
        self.calls.append(("test_iam_permissions", ref))
        return {"permissions": [p for p in permissions if p in self._perms]}


TABLES = {
    "DIM_JOB": {"schema": [("JOB_NO", "STRING"), ("JOB_NAME", "STRING"), ("CONTRACT_AMT", "NUMERIC"), ("START_DT", "DATE")],
                "rows": [{"JOB_NO": "T9901", "JOB_NAME": "Test Clinic", "CONTRACT_AMT": Decimal("1250000.505"), "START_DT": date(2026, 3, 2)}]},
    "FACT_COST": {"schema": [("JOB_NO", "STRING"), ("COST_CODE", "STRING"), ("COST_TYPE", "STRING"), ("DESCR", "STRING"),
                             ("BUDGET", "NUMERIC"), ("ACTUAL", "FLOAT64"), ("CO_ID", "STRING")],
                  "rows": [{"JOB_NO": "T9901", "COST_CODE": "03-3000", "COST_TYPE": "L", "DESCR": "Concrete", "BUDGET": Decimal("100.10"), "ACTUAL": 40.05},
                           {"JOB_NO": "T9901", "COST_CODE": "03-3000", "COST_TYPE": "M", "DESCR": "Concrete", "BUDGET": Decimal("200.20"), "ACTUAL": 10.0},
                           {"JOB_NO": "T9901", "COST_CODE": "09-2100", "COST_TYPE": "S", "DESCR": "Drywall", "BUDGET": Decimal("50"), "ACTUAL": 0},
                           {"JOB_NO": "OTHER", "COST_CODE": "01-0000", "COST_TYPE": "S", "DESCR": "Other job", "BUDGET": Decimal("999"), "ACTUAL": 9}]},
    "FACT_BILLING": {"schema": [("JOB_NO", "STRING"), ("PERIOD", "DATE"), ("BILLED", "NUMERIC"), ("COST", "NUMERIC")],
                     "rows": [{"JOB_NO": "T9901", "PERIOD": date(2026, 10, 31), "BILLED": Decimal("500000"), "COST": Decimal("450000.01")}]},
}
READ_ONLY = {"bigquery.tables.get", "bigquery.tables.getData"}


def make(perms=READ_ONLY, credentials=None) -> tuple[bq.ReadOnlyBigQuery, FakeClient]:
    client = FakeClient(credentials or creds(), TABLES, set(perms))
    return bq.ReadOnlyBigQuery(project=PROJECT, dataset=DATASET, location="", max_gb=2, client_factory=lambda: client), client


# --------------------------------------------------------------------------- lock 4: only SELECT leaves AjaxOS


@pytest.mark.parametrize("sql", [
    "DELETE FROM `p.d.t` WHERE TRUE",
    "SELECT 1; DROP TABLE `p.d.t`",
    "INSERT INTO `p.d.t` (a) VALUES (1)",
    "UPDATE `p.d.t` SET a = 1 WHERE TRUE",
    "MERGE `p.d.t` USING `p.d.s` ON TRUE WHEN MATCHED THEN DELETE",
    "CREATE TABLE `p.d.x` AS SELECT 1",
    "SELECT a FROM `p.d.t` -- comment",
    "SELECT a /* hidden */ FROM `p.d.t`",
    "SELECT 'text' FROM `p.d.t`",
    "EXPORT DATA OPTIONS(uri=@x) AS SELECT 1",
    "CALL `p.d.proc`()",
    "BEGIN SELECT 1 END",
    "WITH x AS (SELECT 1) DELETE FROM `p.d.t` WHERE TRUE",
    "TRUNCATE TABLE `p.d.t`",
])
def test_guard_refuses_anything_but_one_select(sql):
    with pytest.raises(bq.UnsafeConnection):
        bq.assert_select_only(sql)


def test_guard_allows_plain_select_with_awkward_column_names():
    sql = "SELECT `UPDATE_DATE`, `DELETED_FLAG` FROM `p-1234.d.t` WHERE `JOB` = @w0 LIMIT 5"
    assert bq.assert_select_only(sql) == sql


@pytest.mark.parametrize("name", ["a; DROP TABLE x", "x` OR TRUE --", "", "1abc", "a.b", "a b"])
def test_names_are_checked_before_they_reach_sql(name):
    with pytest.raises(bq.BigQueryError):
        bq.build_select(PROJECT, DATASET, "T", [name], {}, 10)
    with pytest.raises(bq.BigQueryError):
        bq.build_select(PROJECT, DATASET, name, ["A"], {}, 10)


def test_values_are_parameters_never_text():
    sql = bq.build_select(PROJECT, DATASET, "DIM_JOB", ["JOB_NAME"], {"JOB_NO": "x'; DROP TABLE y; --"}, 5)
    assert "DROP" not in sql and "@w0" in sql


def test_only_five_read_calls_are_ever_made_on_the_client():
    """If someone adds client.insert_rows / delete_table / load_table_... this test fails the build."""
    allowed = {"list_tables", "get_table", "list_rows", "query", "test_iam_permissions"}
    tree = ast.parse((ROOT / "ajaxos" / "connectors" / "bigquery.py").read_text())
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            target = node.func.value
            is_client = (isinstance(target, ast.Name) and target.id == "client") or (
                isinstance(target, ast.Call) and isinstance(target.func, ast.Attribute) and target.func.attr == "client")
            if is_client:
                called.add(node.func.attr)
    assert called and called <= allowed, called - allowed


def test_nothing_else_talks_to_bigquery():
    users = []
    for f in (ROOT / "ajaxos").rglob("*.py"):
        text = f.read_text()
        if "google.cloud" in text or "google.oauth2" in text or "google.auth" in text:
            users.append(f.relative_to(ROOT).as_posix())
    assert sorted(users) == ["ajaxos/api/bigquery.py", "ajaxos/connectors/bigquery.py"]
    api = (ROOT / "ajaxos" / "api" / "bigquery.py").read_text()
    assert "import google.cloud.bigquery  # noqa" in api  # only to see whether the package is installed


# --------------------------------------------------------------------------- locks 1 and 2: the sign-in


def test_real_client_is_limited_to_the_read_only_scope(monkeypatch):
    monkeypatch.setattr(bq, "settings", replace(bq.settings, bigquery_credentials_json=json.dumps(KEY)))
    client = bq.ReadOnlyBigQuery(project=PROJECT, dataset=DATASET, location="")._real_client()
    assert bq.credential_scopes(client._credentials) == [bq.READ_ONLY_SCOPE]
    assert bq.is_service_identity(client._credentials)


def test_personal_sign_in_is_refused(monkeypatch):
    person = {"type": "authorized_user", "client_id": "x", "client_secret": "y", "refresh_token": "z"}
    monkeypatch.setattr(bq, "settings", replace(bq.settings, bigquery_credentials_json=json.dumps(person)))
    with pytest.raises(bq.UnsafeConnection, match="service account"):
        bq.load_read_only_credentials()


def test_wider_scope_fails_bq1_and_nothing_is_read():
    conn, client = make(credentials=creds("https://www.googleapis.com/auth/cloud-platform"))
    report = conn.check(["DIM_JOB"])
    assert not report.ok and not next(c for c in report.checks if c.id == "BQ-1").ok
    with pytest.raises(bq.UnsafeConnection):
        conn.select("DIM_JOB", ["JOB_NAME"], {"JOB_NO": "T9901"})
    assert not any(c[0] in ("query", "list_rows") for c in client.calls)


# --------------------------------------------------------------------------- lock 3: the account's rights


def test_read_only_account_passes_every_check():
    conn, _ = make()
    report = conn.check(["DIM_JOB", "FACT_COST"])
    assert report.ok, [c for c in report.checks if not c.ok]
    assert [c.id for c in report.checks] == ["BQ-1", "BQ-2", "BQ-3", "BQ-4", "BQ-5"]


def test_account_that_could_change_data_is_refused():
    conn, client = make(perms=READ_ONLY | {"bigquery.tables.updateData"})
    with pytest.raises(bq.UnsafeConnection, match="BQ-4"):
        conn.select("DIM_JOB", ["JOB_NAME"], {"JOB_NO": "T9901"})
    with pytest.raises(bq.UnsafeConnection):
        conn.preview("DIM_JOB")
    assert not any(c[0] in ("query", "list_rows") for c in client.calls)


def test_account_without_read_rights_fails_bq3():
    conn, _ = make(perms={"bigquery.tables.get"})
    assert not next(c for c in conn.check(["DIM_JOB"]).checks if c.id == "BQ-3").ok


def test_select_sends_one_capped_parameterised_select_via_jobs_query():
    conn, client = make()
    rows = conn.select("FACT_COST", ["COST_CODE", "BUDGET"], {"JOB_NO": "T9901"})
    assert len(rows) == 3
    (_, sql, config, method), = [c for c in client.calls if c[0] == "query"]
    assert sql.startswith("SELECT ") and "@w0" in sql and "T9901" not in sql
    assert method == "QUERY"  # jobs.query: the method Google allows with the read-only scope
    assert config.maximum_bytes_billed == 2 * 1024**3
    assert config.labels == {"app": "ajaxos", "access": "read-only"}


def test_select_refuses_unknown_columns_before_querying():
    conn, client = make()
    with pytest.raises(bq.BigQueryError, match="no column"):
        conn.select("FACT_COST", ["NOPE"], {"JOB_NO": "T9901"})
    assert not any(c[0] == "query" for c in client.calls)


def test_preview_reads_pages_without_a_query():
    conn, client = make()
    out = conn.preview("DIM_JOB", limit=5)
    assert out["columns"][0] == "JOB_NO" and out["rows"][0][2] == "1250000.505"
    assert not any(c[0] == "query" for c in client.calls)


# --------------------------------------------------------------------------- the field map


MAP = {
    "_about": "test map",
    "projects": {"table": "DIM_JOB", "job_column": "JOB_NO", "fields": {"name": "JOB_NAME", "contract_value_cents": "CONTRACT_AMT", "start_date": "START_DT"}},
    "budget": {"table": "FACT_COST", "job_column": "JOB_NO", "fields": {"cost_code": "COST_CODE", "description": "DESCR",
                                                                         "original_cents": "BUDGET", "cost_to_date_cents": "ACTUAL"}},
    "billing": {"table": "FACT_BILLING", "job_column": "JOB_NO", "fields": {"period_end": "PERIOD", "billed_to_date_cents": "BILLED", "cost_to_date_cents": "COST"}},
}


def test_map_problems_are_explained():
    _, problems = cmic_mapping.parse({
        "budget": {"table": "FACT_COST", "job_column": "JOB_NO", "fields": {"description": "DESCR", "salary": "PAY"}},
        "payroll": {},
        "billing": {"table": "bad name", "job_column": "JOB_NO", "fields": {"period_end": "PERIOD"}},
    })
    text = " ".join(problems)
    assert "no field salary" in text and "map cost_code" in text and "'payroll'" in text and "'bad name'" in text


def test_map_checked_against_real_columns():
    entries, problems = cmic_mapping.parse(MAP)
    assert not problems
    schemas = {t: {n for n, _ in v["schema"]} for t, v in TABLES.items()}
    assert cmic_mapping.check_columns(entries, schemas) == []
    schemas["FACT_COST"].discard("ACTUAL")
    assert cmic_mapping.check_columns(entries, schemas) == ["budget: FACT_COST has no column ACTUAL."]


def test_money_becomes_cents_without_floating_point_drift():
    assert cmic_mapping.to_cents(Decimal("1250000.505"), "dollars") == 125000051
    assert cmic_mapping.to_cents(40.05, "dollars") == 4005
    assert cmic_mapping.to_cents("$1,234.56", "dollars") == 123456
    assert cmic_mapping.to_cents(None, "dollars") == 0
    assert cmic_mapping.to_cents(Decimal("199"), "cents") == 199


def test_full_cmic_sync_reads_first_then_replaces_rows(app, admin, monkeypatch, tmp_path):
    from ajaxos.db import engine
    from ajaxos.models import BillingPeriod, BudgetLine, Project

    map_file = tmp_path / "map.json"
    map_file.write_text(json.dumps(MAP))
    monkeypatch.setattr(cmic_module, "settings", replace(cmic_module.settings, bigquery_map_file=str(map_file)))
    conn, client = make()
    monkeypatch.setattr(cmic_module, "shared", lambda: conn)

    with Session(engine) as db:
        p = Project(number="T-99-01", name="placeholder", cmic_job_code="T9901")
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add(BudgetLine(project_id=p.id, cost_code="99-9999", description="demo row", source="cmic"))
        db.commit()
        try:
            result = cmic_module.CMiCConnector().sync_project(db, p)
            assert result.ok, result.message
            assert result.counts == {"project": 1, "budget": 2, "billing": 1}
            db.refresh(p)
            assert (p.name, p.contract_value_cents, p.start_date) == ("Test Clinic", 125000051, date(2026, 3, 2))
            lines = {b.cost_code: b for b in db.exec(select(BudgetLine).where(BudgetLine.project_id == p.id)).all()}
            assert set(lines) == {"03-3000", "09-2100"}  # demo row gone, other job's row never read
            assert lines["03-3000"].original_cents == 30030 and lines["03-3000"].cost_to_date_cents == 5005  # cost types added
            assert lines["03-3000"].source_id == "T9901|03-3000"
            bill = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == p.id)).one()
            assert (bill.period_end, bill.billed_to_date_cents, bill.cost_to_date_cents) == (date(2026, 10, 31), 50000000, 45000001)
            # A second sync updates in place: no duplicates.
            assert cmic_module.CMiCConnector().sync_project(db, p).ok
            assert len(db.exec(select(BudgetLine).where(BudgetLine.project_id == p.id)).all()) == 2
            assert all(c[0] != "query" or c[1].startswith("SELECT ") for c in client.calls)
        finally:
            for model in (BudgetLine, BillingPeriod):
                for r in db.exec(select(model).where(model.project_id == p.id)).all():
                    db.delete(r)
            db.delete(p)
            db.commit()


def test_failed_read_changes_nothing(app, monkeypatch, tmp_path):
    from ajaxos.db import engine
    from ajaxos.models import BudgetLine, Project

    broken = dict(MAP, billing={"table": "FACT_BILLING", "job_column": "JOB_NO", "fields": {"period_end": "MISSING_COL"}})
    map_file = tmp_path / "map.json"
    map_file.write_text(json.dumps(broken))
    monkeypatch.setattr(cmic_module, "settings", replace(cmic_module.settings, bigquery_map_file=str(map_file)))
    conn, _ = make()
    monkeypatch.setattr(cmic_module, "shared", lambda: conn)
    with Session(engine) as db:
        p = Project(number="T-99-02", name="untouched", cmic_job_code="T9901")
        db.add(p)
        db.commit()
        db.refresh(p)
        try:
            with pytest.raises(bq.BigQueryError):
                cmic_module.CMiCConnector().sync_project(db, p)
            db.rollback()
            db.refresh(p)
            assert p.name == "untouched"
            assert db.exec(select(BudgetLine).where(BudgetLine.project_id == p.id)).all() == []
        finally:
            db.delete(p)
            db.commit()


# --------------------------------------------------------------------------- the admin routes


def test_bigquery_admin_routes_are_admin_only(admin, pm, viewer):
    r = admin.get("/api/integrations/bigquery")
    assert r.status_code == 200 and r.json()["configured"] is False and "budget" in r.json()["map"]["allowed"]
    assert pm.get("/api/integrations/bigquery").status_code == 403
    assert viewer.get("/api/integrations/bigquery/tables").status_code == 403
    r = admin.post("/api/integrations/bigquery/check")
    assert r.status_code == 400 and "AJAXOS_BIGQUERY_PROJECT" in r.json()["detail"]


def test_underbilling_report_read_from_bigquery_matches_the_spreadsheet(monkeypatch):
    """Same report table as BGI's Excel export: BigQuery types in, identical figures out, one SELECT."""
    from ajaxos.services import underbilling_report as ub
    from tests_support import HEADER, sample_rows

    rows = sample_rows()
    records = []
    for r in rows[1:]:
        rec = dict(zip(HEADER, r))
        rec["SUBJOB_DETAIL"] = [dict(zip(ub.SUB_FIELDS, [f["v"] for f in e["v"]["f"]])) for e in json.loads(rec["SUBJOB_DETAIL"])["v"]]
        for k in ("CONTRACT_VALUE", "COST_TO_DATE", "BILLED_TO_DATE", "UNDERBILLED_AMOUNT", "AR_PAID_AMOUNT", "AP_PAID_AMOUNT", "CASH_POSITION"):
            rec[k] = Decimal(str(rec[k]))
        rec["START_DATE"] = date.fromisoformat(ub.iso_date(rec["START_DATE"]))
        rec["AP_CALCULATION_DATE"] = date(2026, 10, 31)
        records.append(rec)
    table = {"schema": [(h, "RECORD" if h == "SUBJOB_DETAIL" else "STRING") for h in HEADER], "rows": records}
    client = FakeClient(creds(), {"UNDERBILLING_CASHPOSITION_RPT": table}, READ_ONLY)
    conn = bq.ReadOnlyBigQuery(project=PROJECT, dataset=DATASET, location="", max_gb=2, client_factory=lambda: client)
    monkeypatch.setattr(cmic_module, "shared", lambda: conn)
    got, columns, name = cmic_module.CMiCConnector().read_underbilling_report()
    assert name == "UNDERBILLING_CASHPOSITION_RPT" and set(ub.REQUIRED_COLUMNS) <= set(columns)
    a, b = ub.parse_export(rows), ub.parse_records(got, columns)
    assert [(j.code, j.under, j.cash, j.checks, len(j.subs)) for j in a.jobs] == [(j.code, j.under, j.cash, j.checks, len(j.subs)) for j in b.jobs]
    assert b.as_of == "2026-10-31"
    queries = [c for c in client.calls if c[0] == "query"]
    assert len(queries) == 1 and queries[0][1].startswith("SELECT ") and queries[0][3] == "QUERY"


def test_underbilling_table_missing_columns_is_explained(monkeypatch):
    client = FakeClient(creds(), {"UNDERBILLING_CASHPOSITION_RPT": {"schema": [("JOB_CODE", "STRING")], "rows": []}}, READ_ONLY)
    conn = bq.ReadOnlyBigQuery(project=PROJECT, dataset=DATASET, location="", max_gb=2, client_factory=lambda: client)
    monkeypatch.setattr(cmic_module, "shared", lambda: conn)
    with pytest.raises(bq.BigQueryError, match="AJAXOS_BIGQUERY_UNDERBILLING_TABLE"):
        cmic_module.CMiCConnector().read_underbilling_report()
