"""The company Underbilling routes: the stored CMiC months, loading an export, the Excel download.

ELI5: the demo database holds three made-up CMiC month-ends. These tests check the schedule
adds up and uses last month's export for the change column, that a new export can be loaded
from an .xlsx or a .csv (and replaces only its own month), that it feeds the matching project's
Billing & Cash, that the CFO's issued schedule is checked against CMiC, and who may do what.
"""
from __future__ import annotations

import base64
import csv
import io
from datetime import date

from sqlmodel import Session, select

from ajaxos.services import xlsx
from tests_support import sample_rows

B64 = lambda b: base64.b64encode(b).decode()  # noqa: E731


def _xlsx(rows) -> bytes:
    return xlsx.write_workbook([{"name": "UNDERBILLING_DATA", "rows": rows}])


def test_schedule_adds_up_and_uses_last_months_export(admin):
    r = admin.get("/api/company/underbilling").json()
    rep = r["report"]
    assert len(r["months"]) >= 3 and rep["as_of"] == r["months"][-1]
    assert len(rep["periods"]) == 2 and rep["prior"]["as_of"] == r["months"][-2]  # S5 from the stored month before
    cur = rep["cur"]
    assert sum(s["subtotal"][cur] for s in rep["sections"]) == rep["total"][cur] and rep["total_ok"]
    assert all(s["sums_ok"] for s in rep["sections"])
    failed = {c["id"]: c["failed"] for c in rep["checks"]}
    assert failed["E1"] >= 1 and failed["P1"] >= 1 and failed["P2"] >= 1 and failed["E6"] >= 1  # the demo's planted mistakes
    ranks = [ln["rank"] for s in rep["sections"] for ln in s["lines"] if ln["rank"]]
    assert sorted(ranks) == list(range(1, len(ranks) + 1))


def test_job_detail_shows_every_formula_and_ap_by_category(admin):
    rep = admin.get("/api/company/underbilling").json()["report"]
    code = next(ln["code"] for s in rep["sections"] for ln in s["lines"] if ln["type"] == "job")
    d = admin.get(f"/api/company/underbilling/jobs/{code}").json()
    assert [w["rule"] for w in d["worked"]] == ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "P1", "P2"]
    assert [r["id"] for r in d["ap"]["rows"]][:4] == ["GC", "GR", "TRADES", "INS"]
    assert len(d["history"]) >= 3 and d["subs"]
    assert admin.get("/api/company/underbilling/jobs/NOPE").status_code == 404


def test_roles(pm, superintendent, viewer, guest):
    assert pm.get("/api/company/underbilling").status_code == 200
    assert pm.get("/api/company/underbilling").json()["can_load"] is False
    assert superintendent.get("/api/company/underbilling").status_code == 200  # company email: sees CMiC data
    assert viewer.get("/api/company/underbilling/workbook").status_code == 200
    r = guest.get("/api/company/underbilling")  # outside email: no CMiC data at any role
    assert r.status_code == 403 and "company email" in r.json()["detail"]
    body = {"filename": "x.xlsx", "content_base64": B64(_xlsx(sample_rows()))}
    assert pm.post("/api/company/underbilling/exports", json=body).status_code == 403


def test_load_an_xlsx_export_for_its_own_month_and_replace_it(admin, app):
    from ajaxos.db import engine
    from ajaxos.models import BillingPeriod, Project

    with Session(engine) as db:  # a project whose CMiC job code is in the sample export
        p = Project(number="T-UB-1", name="Alpha Tower (test)", cmic_job_code="1000")
        db.add(p)
        db.commit()
        db.refresh(p)
        pid = p.id
    try:
        latest_before = admin.get("/api/company/underbilling").json()["as_of"]
        body = {"filename": "UNDERBILLING_CASHPOSITION_RPT.xlsx", "content_base64": B64(_xlsx(sample_rows())), "as_of": "2025-06-30"}
        load = admin.post("/api/company/underbilling/exports", json=body).json()
        assert (load["jobs"], load["as_of"], load["sheet"], load["source"]) == (4, "2025-06-30", "UNDERBILLING_DATA", "upload")
        rep = admin.get("/api/company/underbilling?as_of=2025-06-30").json()["report"]
        assert rep["total"] == [194000] and rep["periods"] == ["2025-06-30"]
        assert admin.get("/api/company/underbilling").json()["as_of"] == latest_before  # other months untouched
        with Session(engine) as db:  # rule: CMiC's month-end feeds the project's Billing & Cash
            bp = db.exec(select(BillingPeriod).where(BillingPeriod.project_id == pid, BillingPeriod.period_end == date(2025, 6, 30))).one()
            assert (bp.cost_to_date_cents, bp.billed_to_date_cents, bp.source_id) == (60000000, 45000000, "1000|2025-06-30")
        # The same month again, as CSV: replaces it.
        buf = io.StringIO()
        csv.writer(buf).writerows(sample_rows()[:3])
        again = admin.post("/api/company/underbilling/exports", json={"filename": "export.csv", "content_base64": B64(buf.getvalue().encode()),
                                                                   "as_of": "2025-06-30"}).json()
        assert again["jobs"] == 2
        loads = admin.get("/api/company/underbilling?as_of=2025-06-30").json()["loads"]
        assert [x["active"] for x in loads if x["as_of"] == "2025-06-30"] == [True, False]
    finally:
        with Session(engine) as db:
            for bp in db.exec(select(BillingPeriod).where(BillingPeriod.project_id == pid)).all():
                db.delete(bp)
            db.delete(db.get(Project, pid))
            db.commit()


def test_bad_files_get_plain_answers(admin):
    r = admin.post("/api/company/underbilling/exports", json={"filename": "x.xlsx", "content_base64": B64(b"%PDF-1.7")})
    assert r.status_code == 422 and "not an Excel" in r.json()["detail"]
    r = admin.post("/api/company/underbilling/exports", json={"filename": "x.csv", "content_base64": B64(b"JOB_CODE,JOB_NAME\n1,x\n")})
    assert r.status_code == 422 and "Missing columns" in r.json()["detail"]
    rows = sample_rows()
    rows[1][rows[0].index("AP_CALCULATION_DATE")] = None
    for r_ in rows[1:]:
        r_[rows[0].index("AP_CALCULATION_DATE")] = None
    r = admin.post("/api/company/underbilling/exports", json={"filename": "x.xlsx", "content_base64": B64(_xlsx(rows))})
    assert r.status_code == 422 and "which month-end" in r.json()["detail"]
    assert admin.post("/api/company/underbilling/refresh").status_code == 400  # BigQuery not set up here


def test_issued_schedule_is_checked_against_cmic(admin):
    months = admin.get("/api/company/underbilling").json()["months"]
    target = months[-2]
    text = ("row_type,section,job_code,job_name,area_manager,project_executive,underbilling_" + target + ",const_start\n"
            "job,IN_PROCESS,NOT-IN-CMIC,Ghost Job,,,50000,2025-01-01\n"
            "total,,,Total,,,50000,\n")
    assert admin.post("/api/company/underbilling/schedules", json={"filename": "issued.csv", "text": text}).json()["as_of"] == target
    rep = admin.get(f"/api/company/underbilling?as_of={target}").json()["report"]
    assert rep["issued"]["filename"] == "issued.csv" and rep["from_export"] is False
    assert next(c for c in rep["checks"] if c["id"] == "X0")["failed"] == 1
    assert admin.delete(f"/api/company/underbilling/schedules/{target}").json() == {"removed": 1}
    assert admin.get(f"/api/company/underbilling?as_of={target}").json()["report"]["from_export"] is True
    assert admin.post("/api/company/underbilling/schedules", json={"filename": "x.csv", "text": "a,b\n1,2"}).status_code == 422


def test_excel_download_opens_and_ties_out(admin):
    r = admin.get("/api/company/underbilling/workbook").json()
    wb = xlsx.read_workbook(base64.b64decode(r["content_base64"]), "Schedule")
    assert r["filename"].startswith("Underbilling_") and wb["sheet_names"] == ["Schedule", "Jobs", "AP by category", "Data check", "About"]
    rep = admin.get("/api/company/underbilling").json()["report"]
    total_row = next(row for row in wb["rows"] if len(row) > 3 and row[3] == "Total")
    assert total_row[6:6 + len(rep["periods"])] == rep["total"]
