"""API tests: every live tool answers, and every lock holds."""
from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_login_required(app):
    c = TestClient(app)
    c.__enter__()
    assert c.get("/api/projects").status_code == 401
    assert c.post("/api/auth/login", json={"email": "alex.morgan@ajaxbuilding.com", "password": "wrong"},
                  headers={"X-AjaxOS": "1"}).status_code == 401


def test_csrf_header_required(app):
    c = TestClient(app)
    c.__enter__()
    assert c.post("/api/auth/login", json={"email": "x", "password": "y"}).status_code == 400


def test_security_headers(admin):
    r = admin.get("/")
    assert r.status_code == 200
    assert "default-src 'self'" in r.headers["content-security-policy"]


def test_me_and_tools(admin, viewer):
    assert admin.get("/api/auth/me").json()["role"] == "admin"
    tools = {t["id"]: t for t in viewer.get("/api/meta/tools").json()["tools"]}
    assert tools["submittals"]["permission"] == "read"
    assert tools["budget"]["permission"] == "none"
    assert tools["integrations"]["permission"] == "none"


def test_portfolio_visibility(admin, pm):
    assert len(admin.get("/api/projects").json()) == 5  # admins see every job
    mine = pm.get("/api/projects").json()
    assert 0 < len(mine) < 5  # a PM sees only their teams
    other = next(p for p in admin.get("/api/projects").json() if p["id"] not in {m["id"] for m in mine})
    assert pm.get(f"/api/projects/{other['id']}").status_code == 404


def test_every_live_tool_answers(admin, pid):
    for path in ("schedule", "submittals", "rfis", "daily-logs", "deliveries", "inspections", "budget",
                 "change-orders", "billing", "status-report", "directory", "feed"):
        r = admin.get(f"/api/projects/{pid}/{path}")
        assert r.status_code == 200, (path, r.text)
    for path in ("/api/company/underbilling", "/api/integrations", "/api/users", "/api/companies", "/api/ahj",
                 "/api/notifications", "/api/search?q=curtain", "/api/meta/permissions", "/api/audit"):
        assert admin.get(path).status_code == 200, path


def test_viewer_cannot_write_or_see_money(viewer, pid):
    assert viewer.get(f"/api/projects/{pid}/budget").status_code == 403
    assert viewer.post(f"/api/projects/{pid}/rfis", json={"subject": "x"}).status_code == 403
    assert viewer.get("/api/integrations").status_code == 403


def test_rfi_lifecycle(superintendent, pid):
    r = superintendent.post(f"/api/projects/{pid}/rfis", json={"subject": "Embed plate conflict at grid D-4", "assignee": "Atlas Structural Engineers"})
    assert r.status_code == 200, r.text
    rfi = r.json()
    assert rfi["status"] == "Open" and rfi["ball_in_court"] == "Atlas Structural Engineers"
    r = superintendent.patch(f"/api/projects/{pid}/rfis/{rfi['id']}", json={"status": "Closed", "answer": "Shift plate 2 in. east."})
    assert r.json()["status"] == "Closed" and r.json()["closed"] == date.today().isoformat()


def test_submittal_create_links_to_schedule(pm, pid):
    acts = pm.get(f"/api/projects/{pid}/schedule").json()["activities"]
    target = next(a for a in acts if not a["actual_start"] and not a["is_milestone"])
    r = pm.post(f"/api/projects/{pid}/submittals", json={"spec_section": "10 28 00 - Toilet Accessories", "title": "Toilet Accessories - Product Data",
                                                         "activity_id": target["id"], "lead_time_days": 30})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["number"] == "10 28 00-001" and s["activity_code"] == target["code"]


def test_daily_log_save_and_autofill(superintendent, pid):
    day = date.today()
    body = {"notes": "Test log", "status": "Draft", "weather": {"am": "Sunny", "pm": "Sunny", "high": 75, "low": 60},
            "manpower": [{"company": "Summit Drywall & Framing", "trade": "Framing & Drywall", "workers": 12, "hours": 10}]}
    r = superintendent.put(f"/api/projects/{pid}/daily-logs/{day}", json=body)
    assert r.status_code == 200, r.text
    log = r.json()
    assert log["manpower"][0]["workers"] == 12
    assert "deliveries" in log and "activities" in log  # pulled in from the other tools
    assert superintendent.put(f"/api/projects/{pid}/daily-logs/{day + timedelta(days=3)}", json=body).status_code == 422


def test_delivery_rules(superintendent, pid):
    look = superintendent.get(f"/api/projects/{pid}/deliveries").json()["lookahead"]
    act = look[0]
    too_soon = {"company": act["responsible"], "material": "Studs", "gate": "Gate 1", "delivery_date": date.today().isoformat(),
                "slot_start": "07:00", "pallets": 4, "contact_name": "Pat Lee", "contact_phone": "813-555-0101", "activity_id": act["id"]}
    res = superintendent.post(f"/api/projects/{pid}/deliveries/check", json=too_soon).json()
    assert res["outcome"] == "Rejected"
    assert any(c["code"] == "R05" and not c["ok"] for c in res["checks"])


def test_progress_update_recalculates(admin, pid):
    sched = admin.get(f"/api/projects/{pid}/schedule").json()
    a = next(x for x in sched["activities"] if x["actual_start"] and not x["actual_finish"])
    r = admin.patch(f"/api/projects/{pid}/activities/{a['id']}", json={"pct_complete": 100})
    assert r.status_code == 200
    assert r.json()["activity"]["actual_finish"] == date.today().isoformat()


def test_status_report_snapshot(admin, pid):
    live = admin.get(f"/api/projects/{pid}/status-report").json()
    assert live["health"]["status"] in ("On track", "At risk", "Behind")
    assert live["checks"] and all("systems" in c for c in live["checks"])
    snap = admin.post(f"/api/projects/{pid}/status-report/snapshots", json={"kind": "monthly"}).json()
    got = admin.get(f"/api/projects/{pid}/status-report/snapshots/{snap['id']}").json()
    assert got["report"]["project"]["number"] == "24-031"


def test_preferences_round_trip(pm):
    pm.put("/api/prefs/dashboard:test", json={"value": {"widgets": ["a", "b"]}})
    assert pm.get("/api/prefs").json()["dashboard:test"] == {"widgets": ["a", "b"]}


def test_search_finds_rfi_and_project(admin):
    kinds = {r["kind"] for r in admin.get("/api/search?q=24-031").json()["results"]}
    assert "project" in kinds
    assert admin.get("/api/search?q=Curtain").json()["results"]


def test_money_is_redacted_for_roles_without_budget(viewer, pid):
    rep = viewer.get(f"/api/projects/{pid}/status-report").json()
    assert rep["financial"] is None
    assert not any(c["id"].startswith("FIN") for c in rep["checks"])
    card = viewer.get(f"/api/projects/{pid}").json()
    assert card["cost_to_date"] is None and card["projected_variance"] is None


def test_cache_headers_keep_updates_consistent(admin):
    """Website files must be re-checked (no-cache) so an update never mixes old and new files; API answers aren't stored."""
    assert admin.get("/").headers["cache-control"] == "no-cache"
    assert admin.get("/static/js/app.js").headers["cache-control"] == "no-cache"
    assert admin.get("/api/projects").headers["cache-control"] == "no-store"


def test_sqlite_journal_setting_only_accepts_sqlite_modes():
    """AJAXOS_SQLITE_JOURNAL goes into a PRAGMA, so only SQLite's own journal modes are accepted."""
    import pytest
    from ajaxos.config import _journal_mode
    assert _journal_mode("delete") == "DELETE" and _journal_mode(" WAL ") == "WAL"
    for bad in ["", "off; DROP TABLE user", "wal2"]:
        with pytest.raises(ValueError):
            _journal_mode(bad)
