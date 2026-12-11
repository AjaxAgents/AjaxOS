"""Tests for the Submittal & RFI Health rules (SRH-1..6, HI-1) and the monthly scorecard (SC-1..3).

ELI5: a small made-up job where we already know the right answer for every submittal and RFI,
then the same for the monthly checklist: due dates, overdue, who may tick what.
"""
from __future__ import annotations

from datetime import date

import pytest

from ajaxos.services import scorecard as sc
from ajaxos.services import submittal_health as sh

ASOF = date(2026, 12, 8)
SCHEDULE = [
    {"activity_id": "A100", "activity_name": "Install AHU", "start": "2027-01-05", "critical": "yes"},
    {"activity_id": "A200", "activity_name": "Pour L2 deck", "start": "2026-12-01"},
    {"activity_id": "A300", "activity_name": "Curtain wall", "start": "2027-06-01"},
]
SUBMITTALS = [
    {"id": "S-01", "title": "Glazing", "activity_id": "A300", "status": "Open", "lead_days": "60", "review_days": "14", "prep_days": "7"},
    {"id": "S-02", "title": "Rebar", "activity_id": "A200", "status": "Open"},
    {"id": "S-03", "title": "AHU", "activity_id": "A100", "status": "Open", "lead_days": "30", "prep_days": "7"},
    {"id": "S-04", "title": "Ductwork", "activity_id": "A100", "status": "Submitted", "actual_submit": "2026-11-10"},
    {"id": "S-05", "title": "Diffusers", "activity_id": "A100", "status": "Open"},
    {"id": "S-06", "title": "Doors", "activity_id": "A100", "status": "Approved"},
    {"id": "S-07", "title": "Paint", "activity_id": "", "status": "Not approved"},
    {"id": "S-08", "title": "Tile", "activity_id": "A300", "status": "Approved as Noted"},
]
RFIS = [
    {"id": "R-1", "subject": "Duct clash", "activity_id": "A100", "status": "Open", "due_date": "2026-12-01"},
    {"id": "R-2", "subject": "Slab edge", "activity_id": "A200", "status": "Answered"},
    {"id": "R-3", "subject": "Paint spec", "activity_id": "", "status": "Open"},
    {"id": "R-4", "subject": "Mullion", "activity_id": "A300", "status": "Open", "need_by": "2026-12-15", "submitted_date": "2026-12-01"},
]
EXPECTED = {
    "S-02": ("SRH-2", "Critical"), "S-03": ("SRH-3", "Critical"), "S-04": ("SRH-4", "At risk"), "S-05": ("SRH-6", "Watch"),
    "S-07": ("SRH-1", "Data gap"), "R-1": ("SRH-5", "At risk"), "R-3": ("SRH-1", "Data gap"), "R-4": ("SRH-6", "At risk"),
}


def test_every_rule_fires_where_expected():
    r = sh.analyze(SCHEDULE, SUBMITTALS, RFIS, ASOF)
    got = {i["id"]: (i["rule"], i["severity"]) for i in r["issues"]}
    assert got == EXPECTED
    assert r["counts"] == {"Critical": 2, "At risk": 3, "Watch": 1, "Data gap": 2}
    assert (r["open_submittals"], r["open_rfis"]) == (6, 3)
    assert r["health_index"] == 56  # HI-1: 100 - 100 x (2 + 1.5 + 0.5) / 9 = 55.6
    assert [i["id"] for i in r["issues"]][:2] == ["S-02", "S-03"]  # critical first, soonest need first


def test_latest_safe_submission_date_is_need_minus_lead_review_prep():
    s3 = next(i for i in sh.analyze(SCHEDULE, SUBMITTALS, RFIS, ASOF)["issues"] if i["id"] == "S-03")
    assert s3["latest_submit"] == "2026-11-15"  # 2027-01-05 - (30 + 14 + 7)
    assert s3["need_by"] == "2027-01-05" and s3["days_to_need"] == 28 and s3["activity_critical"]


def test_lookahead_and_review_allowance_change_the_answer():
    shorter = {i["id"]: i["rule"] for i in sh.analyze(SCHEDULE, SUBMITTALS, RFIS, ASOF, lookahead=20)["issues"]}
    assert "S-05" not in shorter  # 28 days out, beyond a 20-day look-ahead
    longer = {i["id"]: i["rule"] for i in sh.analyze(SCHEDULE, SUBMITTALS, RFIS, ASOF, review_days=30)["issues"]}
    assert longer["S-04"] == "SRH-6"  # a 30-day review allowance isn't used up yet...
    assert longer["S-05"] == "SRH-3"  # ...but it moves S-05's latest safe submit to Dec 6, already passed


def test_no_records_means_no_index():
    assert sh.analyze([], [], [], ASOF)["health_index"] is None


def test_matches_the_original_prototype_backend():
    """Same answers as the Ajax prototype's backend/server.py, for every severity."""
    original = {  # what backend/server.py health() returns for the data above (worked through by hand)
        "S-02": "Critical", "S-03": "Critical", "S-04": "At risk", "S-05": "Watch", "S-07": "Data gap",
        "R-1": "At risk", "R-3": "Data gap", "R-4": "At risk",
    }
    r = sh.analyze(SCHEDULE, SUBMITTALS, RFIS, ASOF)
    assert {i["id"]: i["severity"] for i in r["issues"]} == original


def test_csv_import_reads_loose_headers_and_refuses_duplicates():
    rows = sh.parse_csv("﻿ID,Title,Activity ID,Status,Ball In Court\nS-1,AHU,A100,Open,Mech sub\n,,,,\n", "submittals")
    assert rows == [{**{f: "" for f in sh.FIELDS["submittals"]}, "id": "S-1", "title": "AHU", "activity_id": "A100",
                     "status": "Open", "ball_in_court": "Mech sub"}]
    with pytest.raises(ValueError, match="twice"):
        sh.parse_csv("id,title\nS-1,a\nS-1,b\n", "submittals")
    with pytest.raises(ValueError, match="activity_id"):
        sh.parse_csv("name,start\nx,2026-01-01\n", "schedule")
    with pytest.raises(ValueError, match="empty"):
        sh.parse_csv("", "rfis")


# --------------------------------------------------------------------------- health API


def test_health_report_and_roles(pm, viewer, superintendent, pid):
    r = pm.get(f"/api/projects/{pid}/health")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_submittals"] > 0 and set(body["counts"]) == set(sh.SEVERITIES)
    assert all(i["rule"].startswith("SRH-") for i in body["issues"])
    assert viewer.get(f"/api/projects/{pid}/health").status_code == 200
    assert superintendent.get(f"/api/projects/{pid}/health/summary").status_code == 200
    assert viewer.post(f"/api/projects/{pid}/health/snapshots", json={}).status_code == 403
    assert pm.get(f"/api/projects/{pid}/health?lookahead=0").status_code == 422


def test_snapshot_save_list_delete(pm, pid):
    s = pm.post(f"/api/projects/{pid}/health/snapshots", json={"lookahead": 42, "review_days": 14}).json()
    assert s["created_by"] and "payload" not in s
    listed = pm.get(f"/api/projects/{pid}/health").json()["snapshots"]
    assert any(x["id"] == s["id"] for x in listed)
    assert pm.delete(f"/api/projects/{pid}/health/snapshots/{s['id']}").json() == {"ok": True}
    assert pm.delete(f"/api/projects/{pid}/health/snapshots/{s['id']}").status_code == 404


def test_csv_import_links_to_the_live_schedule(pm, pid):
    acts = pm.get(f"/api/projects/{pid}/schedule").json()
    code = next(a["code"] for a in acts["activities"] if not a["is_milestone"] and a.get("early_start"))
    csv = f"id,title,activity_id,status,lead_days\nX-1,Imported item,{code},Open,10\nX-2,No link,,Open,0\n"
    r = pm.post(f"/api/projects/{pid}/health/imports/submittals", json={"filename": "log.csv", "text": csv})
    assert r.json() == {"kind": "submittals", "rows": 2}
    rep = pm.get(f"/api/projects/{pid}/health?source=import").json()
    assert rep["total_submittals"] == 2 and rep["quality"]["linked"] == 1
    assert {i["id"]: i["rule"] for i in rep["issues"]}.get("X-2") == "SRH-1"
    assert pm.post(f"/api/projects/{pid}/health/imports/submittals", json={"text": "title\nx\n"}).status_code == 422
    assert pm.delete(f"/api/projects/{pid}/health/imports").json()["cleared"] == 1


# --------------------------------------------------------------------------- scorecard


def test_due_dates_clamp_to_short_months():
    assert sc.due_date("2027-02", 31) == date(2027, 2, 28)
    assert sc.due_date("2028-02", 30) == date(2028, 2, 29)
    assert sc.due_date("2026-12", 5) == date(2026, 12, 5)


def test_status_rules():
    assert sc.status(True, date(2020, 1, 1), date(2026, 1, 1)) == "Complete"
    assert sc.status(False, date(2025, 12, 31), date(2026, 1, 1)) == "Overdue"
    assert sc.status(False, date(2026, 1, 1), date(2026, 1, 1)) == "Pending"
    rows = [{"done": True, "status": "Complete"}, {"done": False, "status": "Overdue"}, {"done": False, "status": "Pending"}]
    assert sc.stats(rows) == {"total": 3, "done": 1, "overdue": 1, "outstanding": 2, "rate": 33}


def test_scorecard_checklist_tick_and_roles(pm, viewer, superintendent, pid):
    r = pm.get(f"/api/projects/{pid}/scorecard?month=2026-11").json()
    assert len(r["items"]) == 20 and r["stats"]["total"] == 20 and r["categories"][0] == "Schedule"
    item = r["items"][0]
    assert item["due"] == "2026-11-05" and item["status"] == "Overdue"  # November is past
    done = pm.patch(f"/api/projects/{pid}/scorecard/2026-11/{item['item_id']}", json={"done": True, "note": "Uploaded to Procore"}).json()
    assert done["status"] == "Complete" and done["completed_by"] and done["note"] == "Uploaded to Procore"
    moved = pm.patch(f"/api/projects/{pid}/scorecard/2026-11/{item['item_id']}", json={"due": "2026-11-20"}).json()
    assert moved["due"] == "2026-11-20"
    assert viewer.patch(f"/api/projects/{pid}/scorecard/2026-11/{item['item_id']}", json={"done": False}).status_code == 403
    assert superintendent.patch(f"/api/projects/{pid}/scorecard/2026-11/{item['item_id']}", json={"done": False}).status_code == 403
    assert pm.get(f"/api/projects/{pid}/scorecard?month=2026-13").status_code == 422
    hist = pm.get(f"/api/projects/{pid}/scorecard-history").json()
    nov = next(h for h in hist if h["month"] == "2026-11")
    assert nov["done"] == 1 and nov["rate"] == 5


def test_regional_view_respects_project_visibility(admin, superintendent):
    all_rows = admin.get("/api/scorecard/regional?month=2026-11").json()["projects"]
    own = superintendent.get("/api/scorecard/regional?month=2026-11").json()["projects"]
    assert len(own) <= len(all_rows) and {p["project_id"] for p in own} <= {p["project_id"] for p in all_rows}
    assert all(set(p["by_category"]) == set(sc.CATEGORIES) for p in all_rows)


def test_only_executives_and_admins_change_the_shared_checklist(admin, pm, pid):
    body = {"title": "Commissioning plan update", "category": "Project Health", "due_day": 20}
    assert pm.post("/api/scorecard/items", json=body).status_code == 403
    it = admin.post("/api/scorecard/items", json=body).json()
    assert any(i["item_id"] == it["id"] for i in admin.get(f"/api/projects/{pid}/scorecard").json()["items"])
    assert admin.delete(f"/api/scorecard/items/{it['id']}").json() == {"ok": True}
    assert not any(i["item_id"] == it["id"] for i in admin.get(f"/api/projects/{pid}/scorecard").json()["items"])
    assert admin.post("/api/scorecard/items", json={**body, "category": "Lunch"}).status_code == 422


def test_saved_health_review_shows_as_evidence(pm, pid):
    month = pm.get(f"/api/projects/{pid}/scorecard").json()["month"]
    pm.post(f"/api/projects/{pid}/health/snapshots", json={})
    item = next(i for i in pm.get(f"/api/projects/{pid}/scorecard?month={month}").json()["items"] if i["title"] == "RFI and submittal health report")
    assert item["evidence"].startswith("Health review saved") and item["done"] is False  # a hint, never auto-ticked
