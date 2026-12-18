"""Submittal & RFI Health: the project's own lists, where each list comes from (SRH-7), and adding projects by hand.

ELI5: the health tool reads three lists. Each comes live from its system (Procore, P6) or from the project's own copy,
which can be filled by a CSV, by another system sending JSON, or by typing rows in. These tests push lists through the
API the way a future integration would, type rows in and take them out, mix sources, and check that bad data gets a
clear "no" instead of being stored.
"""
from __future__ import annotations

from datetime import date

import pytest

from ajaxos.services import submittal_health as sh


def test_clean_rows_matches_columns_loosely_and_refuses_bad_rows():
    rows = sh.clean_rows([{"ID": "S-1", "Title": "AHU", "Lead Days": 60, "required-on-site": date(2027, 6, 1), "extra": "dropped"}], "submittals")
    assert rows == [{**{f: "" for f in sh.FIELDS["submittals"]}, "id": "S-1", "title": "AHU", "lead_days": "60", "required_on_site": "2027-06-01"}]
    assert sh.clean_rows([{"id": "x" * 900}], "rfis")[0]["id"] == "x" * sh.MAX_FIELD_CHARS  # cut, not stored whole
    for bad, kind in (({"id": "A"}, "submittals"), ([{"title": "no id"}], "submittals"), ([{"id": "A"}, {"id": "A"}], "rfis"),
                      (["just text"], "rfis"), ([{"id": "A", "title": {"nested": 1}}], "submittals"), ([{"id": "A"}], "photos")):
        with pytest.raises(ValueError):
            sh.clean_rows(bad, kind)
    assert sh.clean_rows([{"id": ""}, {"id": "B"}], "rfis", skip_blank_ids=True) == [{**{f: "" for f in sh.FIELDS["rfis"]}, "id": "B"}]


def test_srh7_each_list_goes_live_when_its_system_is_connected():
    assert sh.default_sources({"schedule": True, "submittals": False, "rfis": False}) == {"schedule": "live", "submittals": "list", "rfis": "list"}
    assert sh.source_label({"schedule": "live", "submittals": "live", "rfis": "live"}) == "live"
    assert sh.source_label({"schedule": "list", "submittals": "list", "rfis": "list"}) == "lists"
    assert sh.source_label({"schedule": "live", "submittals": "list", "rfis": "list"}) == "schedule:live,submittals:list,rfis:list"


def test_a_system_can_push_a_list_and_people_can_edit_it(admin, pm, viewer, pid):
    base = f"/api/projects/{pid}/health"
    subs = [{"id": "P-1", "title": "Pushed AHU", "status": "Open", "activity_id": "", "lead_days": 20},
            {"id": "P-2", "title": "Pushed chiller", "status": "Approved"}]
    r = pm.put(f"{base}/lists/submittals", json={"rows": subs, "filename": "procore-export-job"})
    assert r.status_code == 200 and r.json() == {"kind": "submittals", "rows": 2}
    got = pm.get(f"{base}/lists/submittals").json()
    assert got["via"] == "api" and got["id_field"] == "id" and [x["id"] for x in got["items"]] == ["P-1", "P-2"]
    assert viewer.get(f"{base}/lists/submittals").status_code == 200
    assert viewer.put(f"{base}/lists/submittals", json={"rows": subs}).status_code == 403
    assert pm.put(f"{base}/lists/submittals", json={"rows": [{"title": "no id"}]}).status_code == 422
    assert pm.put(f"{base}/lists/photos", json={"rows": []}).status_code == 404

    # Typed in: a new ID is added; a repeated one is refused; a row can be taken out again.
    r = pm.post(f"{base}/lists/submittals/rows", json={"row": {"id": "T-9", "title": "Typed in", "status": "Open"}})
    assert r.status_code == 200 and r.json()["rows"] == 3
    assert pm.post(f"{base}/lists/submittals/rows", json={"row": {"id": "P-1", "title": "again"}}).status_code == 422
    assert pm.get(f"{base}/lists/submittals").json()["via"] == "typed"
    assert pm.delete(f"{base}/lists/submittals/rows/T-9").json()["rows"] == 2
    assert pm.delete(f"{base}/lists/submittals/rows/T-9").status_code == 404

    # Mixed sources: submittals from the list, the rest live. The approved one is closed; P-1 has no link (SRH-1).
    rep = pm.get(f"{base}?submittals=list").json()
    assert rep["sources"] == {"schedule": "live", "submittals": "list", "rfis": "live"} and rep["source"].startswith("schedule:live")
    assert rep["total_submittals"] == 2 and rep["open_submittals"] == 1 and rep["total_rfis"] > 0
    assert {i["id"]: i["rule"] for i in rep["issues"] if i["type"] == "Submittal"} == {"P-1": "SRH-1"}
    assert {i["kind"]: i["via"] for i in rep["imports"]}["submittals"] == "typed"  # last changed by hand
    assert rep["live_available"] == {"schedule": True, "submittals": True, "rfis": True}  # demo data stands in
    assert {"health.list.put", "health.list.add", "health.list.delete"} <= {e["action"] for e in admin.get("/api/audit").json()}
    pm.delete(f"{base}/imports")


def test_saving_a_review_twice_on_one_day_replaces_it(pm, pid):
    base = f"/api/projects/{pid}/health"
    first = pm.post(f"{base}/snapshots", json={"asof": "2026-11-02"}).json()
    second = pm.post(f"{base}/snapshots", json={"asof": "2026-11-02"}).json()
    other = pm.post(f"{base}/snapshots", json={"asof": "2026-11-02", "sources": {"submittals": "list"}}).json()
    ids = [s["id"] for s in pm.get(base).json()["snapshots"] if s["review_date"] == "2026-11-02"]
    assert first["id"] not in ids and second["id"] in ids and other["id"] in ids  # different sources = a separate review
    assert second["data_source"] == "live" and other["data_source"] == "schedule:live,submittals:list,rfis:live"
    for sid in ids:
        pm.delete(f"{base}/snapshots/{sid}")


def test_admins_add_projects_by_hand(admin, pm):
    r = admin.post("/api/projects", json={"number": "26-901", "name": "Hand-Added  Clinic", "city": "Orlando", "state": "FL"})
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["number"] == "26-901" and p["name"] == "Hand-Added Clinic" and p["stage"] == "Construction" and p["open_rfis"] == 0
    assert any(x["id"] == p["id"] for x in admin.get("/api/projects").json())
    assert admin.post("/api/projects", json={"number": "26-901", "name": "Again"}).status_code == 409
    assert admin.post("/api/projects", json={"number": "26-902", "name": "X", "stage": "Daydreaming"}).status_code == 422
    assert admin.post("/api/projects", json={"number": " ", "name": "X"}).status_code == 422
    assert pm.post("/api/projects", json={"number": "26-903", "name": "Not mine to add"}).status_code == 403
    # The health tool works on it straight away from lists, before any system knows the job.
    base = f"/api/projects/{p['id']}/health"
    admin.put(f"{base}/lists/schedule", json={"rows": [{"activity_id": "A100", "activity_name": "Set AHU", "start": "2027-03-01"}]})
    admin.put(f"{base}/lists/submittals", json={"rows": [{"id": "S-1", "title": "AHU", "activity_id": "A100", "status": "Open", "lead_days": 400}]})
    rep = admin.get(f"{base}?schedule=list&submittals=list&rfis=list").json()
    assert rep["source"] == "lists" and [i["rule"] for i in rep["issues"]] == ["SRH-3"]  # 400 days of lead time: too late
