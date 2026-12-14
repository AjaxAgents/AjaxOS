"""Who may see CMiC data, and the CMiC Data / My CMiC Jobs pages.

ELI5: CMiC hands AjaxOS every job's figures at once, so AjaxOS has to decide who may look.
Rule: anyone signed in with a company email sees all of it; nobody else sees any of it, whatever
their role; an admin can set one person to Always or Never. These tests try the rule from both
sides (including look-alike addresses), then use the two pages: filters, the saved job list,
and reports that remember their jobs.
"""
from __future__ import annotations

import base64
from types import SimpleNamespace

from ajaxos.registry import email_domain, gate_open, user_allows
from ajaxos.services import xlsx


def person(email, access="auto", role="viewer"):
    return SimpleNamespace(email=email, cmic_access=access, role=role)


def test_company_email_rule_is_an_exact_domain_match():
    assert gate_open(person("pat@ajaxbuildingcompany.com"), "cmic")
    assert gate_open(person("Pat.Lee@AjaxBuildingCompany.com"), "cmic")
    for sneaky in ("pat@ajaxbuildingcompany.com.evil.net", "ajaxbuildingcompany.com@evil.net", "pat@notajaxbuildingcompany.com",
                   "pat@sub.ajaxbuildingcompany.com", "pat@gmail.com", "ajaxbuildingcompany.com", "@ajaxbuildingcompany.com", ""):
        assert not gate_open(person(sneaky), "cmic"), sneaky
    assert email_domain("a@b@ajaxbuildingcompany.com") == "ajaxbuildingcompany.com"


def test_admin_choice_beats_the_domain():
    assert not gate_open(person("pat@ajaxbuildingcompany.com", "never"), "cmic")
    assert gate_open(person("consultant@outside.example.com", "always"), "cmic")
    assert not gate_open(person("x@ajaxbuildingcompany.com"), "unknown-gate")  # unknown locks stay shut


def test_gate_sits_on_top_of_the_role():
    assert user_allows(person("pat@ajaxbuildingcompany.com"), "cmic_data")
    assert not user_allows(person("pat@outside.example.com"), "cmic_data")
    assert not user_allows(person("pat@ajaxbuildingcompany.com", role="viewer"), "underbilling", "write")  # still role-limited
    assert user_allows(person("pat@outside.example.com"), "rfis")  # ungated tools don't care about the email


def test_menus_and_routes_agree_for_an_outside_person(guest, viewer):
    tools = {t["id"]: t["permission"] for t in guest.get("/api/meta/tools").json()["tools"]}
    assert tools["cmic_data"] == tools["cmic_mine"] == tools["underbilling"] == "none"
    for url in ("/api/cmic/jobs", "/api/cmic/mine", "/api/cmic/reports", "/api/company/underbilling"):
        r = guest.get(url)
        assert r.status_code == 403 and "company email" in r.json()["detail"], url
    assert viewer.get("/api/cmic/jobs").status_code == 200  # same role, company email


def test_admin_can_switch_one_person_on_and_off(admin, guest, superintendent):
    users = admin.get("/api/users").json()
    g = next(u for u in users["users"] if u["email"].startswith("jordan.lee@"))
    s = next(u for u in users["users"] if u["email"].startswith("marcus.bell@"))
    assert g["cmic_ok"] is False and s["cmic_ok"] is True and users["cmic_domains"]
    try:
        assert admin.patch(f"/api/users/{g['id']}", json={"cmic_access": "always"}).json()["cmic_ok"] is True
        assert guest.get("/api/cmic/jobs").status_code == 200
        assert admin.patch(f"/api/users/{s['id']}", json={"cmic_access": "never"}).json()["cmic_ok"] is False
        assert superintendent.get("/api/cmic/jobs").status_code == 403
        assert admin.patch(f"/api/users/{s['id']}", json={"cmic_access": "maybe"}).status_code == 422
        actions = [a["action"] for a in admin.get("/api/audit").json()[:5]]
        assert "user.cmic_access" in actions
    finally:
        admin.patch(f"/api/users/{g['id']}", json={"cmic_access": "auto"})
        admin.patch(f"/api/users/{s['id']}", json={"cmic_access": "auto"})


def test_cmic_data_rows_and_filter_choices(viewer):
    d = viewer.get("/api/cmic/jobs").json()
    assert d["as_of"] == d["months"][-1] and len(d["jobs"]) >= 30 and d["prior_as_of"]
    j = d["jobs"][0]
    for k in ("code", "name", "px", "status", "contract", "cost", "billed", "under", "cash", "ap_gc", "ap_trades", "under_band",
              "size_band", "failed", "under_change"):
        assert k in j
    assert j["under"] == j["cost"] - j["billed"]  # E1
    for f in ("bu", "px", "region", "area_manager", "status", "under_band", "size_band", "failed"):
        assert d["facets"][f], f
    assert {"E1", "P1", "P2", "E6"} <= set(d["facets"]["failed"])
    one = viewer.get(f"/api/cmic/jobs/{j['code']}").json()
    assert one["job"]["code"] == j["code"] and one["worked"][0]["rule"] == "E1"


def test_my_jobs_are_saved_per_person_and_validated(pm, superintendent):
    all_jobs = pm.get("/api/cmic/mine").json()["all_jobs"]
    codes = [all_jobs[3]["code"], all_jobs[10]["code"], "NOT-A-JOB"]
    assert pm.put("/api/cmic/mine", json={"codes": codes + [codes[0]]}).json()["selection"] == codes  # duplicates dropped
    mine = pm.get("/api/cmic/mine").json()
    assert [j["code"] for j in mine["jobs"]] == codes[:2] and mine["missing"] == ["NOT-A-JOB"]
    assert len(mine["jobs"][0]["history"]) >= 3
    assert superintendent.get("/api/cmic/mine").json()["selection"] != codes  # someone else's list is their own
    assert pm.put("/api/cmic/mine", json={"codes": ["<script>"]}).status_code == 422
    pm.put("/api/cmic/mine", json={"codes": []})


def test_reports_remember_their_jobs_and_stay_private(pm, superintendent):
    all_jobs = pm.get("/api/cmic/mine").json()["all_jobs"]
    picks = [all_jobs[0]["code"], all_jobs[5]["code"]]
    r = pm.post("/api/cmic/reports", json={"title": "Weekly PX review", "job_codes": picks, "sections": ["summary", "ap", "trend"]}).json()
    assert r["job_codes"] == picks and r["sections"] == ["summary", "ap", "trend"]
    last = pm.get("/api/cmic/mine").json()["last_report"]
    assert last["id"] == r["id"] and last["job_codes"] == picks  # the next report starts from this selection
    full = pm.get(f"/api/cmic/reports/{r['id']}").json()
    assert [j["code"] for j in full["data"]["jobs"]] == picks
    assert full["data"]["totals"]["under"] == sum(j["under"] for j in full["data"]["jobs"])
    assert set(full["data"]["detail"]) == set(picks) and full["data"]["history"]
    wb = xlsx.read_workbook(base64.b64decode(pm.get(f"/api/cmic/reports/{r['id']}/workbook").json()["content_base64"]), "Jobs")
    assert wb["sheet_names"] == ["Jobs", "AP by category", "Underbilled by month", "About"] and len(wb["rows"]) == len(picks) + 2
    assert superintendent.get(f"/api/cmic/reports/{r['id']}").status_code == 404  # another person's report
    assert superintendent.delete(f"/api/cmic/reports/{r['id']}").status_code == 404
    assert pm.post("/api/cmic/reports", json={"title": "x", "job_codes": []}).status_code == 422
    assert pm.delete(f"/api/cmic/reports/{r['id']}").json() == {"ok": True}


def test_menu_says_why_cmic_is_locked(guest, viewer):
    """An outside person's menu marks the CMiC tools as blocked by the email lock (not by their role)."""
    tools = {t["id"]: t for t in guest.get("/api/meta/tools").json()["tools"]}
    assert tools["cmic_data"]["permission"] == "none" and tools["cmic_data"]["gate_blocked"] is True
    assert tools["users"]["gate_blocked"] is False  # no gate: it's the role
    mine = {t["id"]: t for t in viewer.get("/api/meta/tools").json()["tools"]}
    assert mine["cmic_data"]["gate_blocked"] is False and mine["cmic_data"]["permission"] == "read"
