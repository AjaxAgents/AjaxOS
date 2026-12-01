"""The browser-preview bridge must drive the real app without a network server.

ELI5: preview/bridge.py is what runs inside the browser. Here we run it in ordinary Python
(in a separate process, because it rewires a few library functions) and check it can build
the demo data, sign in, and answer API calls - the same path the browser takes.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import asyncio, json, sys
sys.path.insert(0, 'preview')
import bridge
print(bridge.start())
async def go():
    out = {}
    r = json.loads(await bridge.request('POST', '/api/auth/login', json.dumps({'email': 'marcus.bell@ajaxbuilding.com', 'password': 'AjaxOS2026!'})))
    out['login'] = r['status']
    r = json.loads(await bridge.request('GET', '/api/projects'))
    out['projects'] = len(json.loads(r['body']))
    r = json.loads(await bridge.request('GET', '/api/integrations'))
    out['locked'] = r['status']
    r = json.loads(await bridge.request('POST', '/api/auth/logout', '{}'))
    r = json.loads(await bridge.request('GET', '/api/projects'))
    out['after_logout'] = r['status']
    print(json.dumps(out))
asyncio.run(go())
"""


def test_bridge_runs_the_app_in_process():
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "AJAXOS_DATABASE_URL": f"sqlite:///{tmp}/preview.db", "PYTHONPATH": str(ROOT)}
        proc = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "seeded"
    result = json.loads(lines[-1])
    assert result == {"login": 200, "projects": 2, "locked": 403, "after_logout": 401}
