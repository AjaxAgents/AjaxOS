"""Live mode: AjaxOS with demo mode off, as the real site runs before any outside system is connected.

ELI5: we start a second, separate AjaxOS (its own process and empty database, demo mode off, one named admin and a
server setup code) and check that it holds nothing made-up, that the admin can set a password with the code exactly
once, and that every tool whose system isn't connected says "to be implemented" - on the menu AND at the server.
Then the admin adds a project by hand and uses Submittal & RFI Health on it from the project's own lists.
It runs in its own process because the settings are read once, when AjaxOS starts.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = r'''
import json
from fastapi.testclient import TestClient
from ajaxos.main import create_app

H = {"X-AjaxOS": "1"}
out = {}
with TestClient(create_app()) as c:
    c.headers.update(H)
    out["demo_accounts"] = c.get("/api/auth/demo-accounts").json()
    out["demo_link"] = c.get("/api/auth/demo-link").json()
    out["login_before"] = c.post("/api/auth/login", json={"email": "boss@ajaxbuilding.com", "password": ""}).status_code
    out["setup_wrong"] = c.post("/api/auth/setup", json={"email": "boss@ajaxbuilding.com", "code": "WRONG-CODE-0000", "password": "a long enough password"}).status_code
    out["setup_stranger"] = c.post("/api/auth/setup", json={"email": "stranger@ajaxbuilding.com", "code": "live-test-2026", "password": "a long enough password"}).status_code
    r = c.post("/api/auth/setup", json={"email": "Boss@AjaxBuilding.com", "code": "live-test-2026", "password": "a long enough password"})
    out["setup"] = r.status_code
    out["me"] = c.get("/api/auth/me").json()
    out["app"] = c.get("/api/meta/app").json()
    out["projects"] = c.get("/api/projects").json()
    out["ahj"] = c.get("/api/ahj").json()
    out["users"] = [u["email"] for u in c.get("/api/users").json()["users"]]
    out["tools"] = {t["id"]: [t["status"], t["waiting_for"]] for t in c.get("/api/meta/tools").json()["tools"]}
    out["cmic_jobs"] = [c.get("/api/cmic/jobs").status_code, c.get("/api/cmic/jobs").json()["detail"]]
    out["underbilling"] = c.get("/api/company/underbilling").status_code
    proj = c.post("/api/projects", json={"number": "26-100", "name": "Live Test Job", "city": "Tampa", "state": "FL"}).json()
    base = f"/api/projects/{proj['id']}/health"
    out["put_list"] = c.put(f"{base}/lists/submittals", json={"rows": [{"id": "S-1", "title": "AHU", "status": "Open"}]}).status_code
    rep = c.get(base).json()
    out["health"] = [rep["sources"], rep["live_available"], rep["total_submittals"], [i["rule"] for i in rep["issues"]]]
    out["schedule_api"] = c.get(f"/api/projects/{proj['id']}/schedule").status_code
    out["setup_again"] = c.post("/api/auth/setup", json={"email": "boss@ajaxbuilding.com", "code": "live-test-2026", "password": "another long password"}).status_code
    c.post("/api/auth/logout")
    out["login_after"] = c.post("/api/auth/login", json={"email": "boss@ajaxbuilding.com", "password": "a long enough password"}).status_code
print("RESULT " + json.dumps(out))
'''


def test_live_site_has_no_demo_data_and_waits_for_its_connectors():
    tmp = Path(tempfile.mkdtemp(prefix="ajaxos-live-"))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AJAXOS_", "PROCORE_", "P6_", "OUTBUILD_", "CMIC_", "GOOGLE_"))}
    env.update({"AJAXOS_DATABASE_URL": f"sqlite:///{tmp}/live.db", "AJAXOS_DEMO_MODE": "0",
                "AJAXOS_ADMIN_EMAILS": "boss@ajaxbuilding.com", "AJAXOS_SETUP_CODE": "LIVE-TEST-2026",
                "AJAXOS_DEMO_URL": "https://demo.example.test/"})
    run = subprocess.run([sys.executable, "-c", SCRIPT], env=env, cwd=Path(__file__).resolve().parents[1],
                         capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout.split("RESULT ", 1)[1])

    # Nothing made-up: no demo accounts, projects, building departments or other people.
    assert out["demo_accounts"] == [] and out["projects"] == [] and out["ahj"] == []
    assert out["demo_link"] == {"url": "https://demo.example.test"}  # the Demo button goes to the separate demo site
    assert out["users"] == ["boss@ajaxbuilding.com"]
    assert out["app"]["demo_mode"] is False and set(out["app"]["connectors"].values()) == {"off"}

    # The named admin starts with no password and uses the server's code exactly once (ACC-2).
    assert out["login_before"] == 401 and out["setup_wrong"] == 400 and out["setup_stranger"] == 400
    assert out["setup"] == 200 and out["me"]["role"] == "admin" and out["me"]["name"] == "Boss"
    assert out["setup_again"] == 400 and out["login_after"] == 200

    # Tools wait for their systems; AjaxOS's own tools work. The server agrees with the menu.
    tools = out["tools"]
    assert tools["portfolio"] == ["construction", ["Procore", "CMiC (BigQuery)"]]
    assert tools["cmic_data"] == ["construction", ["CMiC (BigQuery)"]] and tools["company_directory"] == ["construction", ["Procore"]]
    assert tools["schedule"] == ["construction", ["Primavera P6", "Outbuild"]]
    for open_tool in ("users", "integrations", "cheatsheet", "ahj_directory", "deliveries", "inspections"):
        assert tools[open_tool] == ["live", []], open_tool
    assert tools["company_reports"][0] == "construction"  # not built yet, in any mode
    assert out["cmic_jobs"][0] == 403 and "isn't turned on yet" in out["cmic_jobs"][1] and "CMiC" in out["cmic_jobs"][1]
    assert out["underbilling"] == 403

    # Submittal & RFI Health works before any system is connected: an admin adds the job by hand and the tool reads
    # the project's own lists (SRH-7 picks "list" for everything while nothing is connected).
    assert tools["submittal_health"] == ["live", []] and out["put_list"] == 200
    lists = {"schedule": "list", "submittals": "list", "rfis": "list"}
    assert out["health"] == [lists, {k: False for k in lists}, 1, ["SRH-1"]]
    assert out["schedule_api"] == 403  # the P6-fed Schedule tool still waits for P6
