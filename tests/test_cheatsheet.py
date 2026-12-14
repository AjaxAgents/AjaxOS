"""The CheatSheet stays complete and true to the code.

ELI5: the CheatSheet (docs/cheatsheet/ -> CheatSheet.md and static/cheatsheet.json) is only useful if it matches the code
today. These tests fail when someone changes code without rebuilding it, when a link points at code that's gone, when a
function has no explanation, or when a live tool has no chapter. They also check the code viewer only hands out the files
on its list.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

from ajaxos.registry import TOOLS

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("cheatsheet_builder", ROOT / "scripts" / "cheatsheet.py")
cs = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = cs  # dataclasses look their module up by name
_spec.loader.exec_module(cs)


def test_every_link_resolves_and_files_are_up_to_date():
    """Every @code and #heading link resolves, and the committed CheatSheet.md / cheatsheet.json match a fresh build."""
    markdown, data, errors = cs.build()
    assert errors == [], "Broken CheatSheet references:\n" + "\n".join(errors)
    assert cs.OUT_MD.read_text(encoding="utf-8") == markdown, "CheatSheet.md is stale: run python scripts/cheatsheet.py"
    assert cs.OUT_JSON.read_text(encoding="utf-8") == cs.dump_json(data), "cheatsheet.json is stale: run python scripts/cheatsheet.py"


def test_every_function_has_an_explanation():
    """Every function, method and class (outside tests) carries its own plain-English comment."""
    gaps = [f"{s.path}:{s.start} {s.name}" for s in cs.Code().missing()]
    assert gaps == [], "Explain these (docstring or a comment right above them):\n" + "\n".join(gaps)


def test_every_tool_has_a_chapter():
    """Each tool (live or on the way) opens a chapter from its page's book button."""
    _, data, _ = cs.build()
    covered = {t for ch in data["chapters"] for t in ch["tools"]}
    missing = [t.id for t in TOOLS if t.id not in covered]
    assert missing == [], f"No CheatSheet chapter lists these tools: {missing}"


def test_links_point_at_the_named_code():
    """A symbol link lands on the line that defines it (so line numbers can't drift)."""
    code = cs.Code()
    r = code.resolve("ajaxos/registry.py:gate_open")
    lines = code.text["ajaxos/registry.py"].split("\n")
    assert lines[r["start"] - 1].startswith("def gate_open(")
    assert r["end"] > r["start"]
    r = code.resolve("ajaxos/static/js/ui/table.js:DataTable.save")
    assert code.text[r["path"]].split("\n")[r["start"] - 1].strip().startswith("save()")
    md = re.sub(r"^```.*?^```", "", cs.OUT_MD.read_text(encoding="utf-8"), flags=re.S | re.M)  # examples aside
    assert "](ajaxos/registry.py#L" in md and "](@" not in md


def test_json_matches_markdown_anchors():
    """The in-app reader and GitHub use the same heading anchors."""
    data = json.loads(cs.OUT_JSON.read_text(encoding="utf-8"))
    md = cs.OUT_MD.read_text(encoding="utf-8")
    for ch in data["chapters"]:
        assert f"](#{ch['id']})" in md
        assert ch["blocks"][0]["t"] == "h" and ch["blocks"][0]["anchor"] == ch["id"]


def test_code_viewer_serves_only_listed_files(viewer, guest):
    """The code viewer hands out CheatSheet files and nothing else (no ../, no .env, no database)."""
    for who in (viewer, guest):
        ok = who.get("/api/cheatsheet/code", params={"path": "ajaxos/registry.py"})
        assert ok.status_code == 200 and "def gate_open" in ok.json()["text"]
    for bad in ["../ajaxos/registry.py", "ajaxos/../ajaxos/registry.py", ".env", "data/ajaxos.db", "/etc/passwd",
                "ajaxos/static/js/ui/icons.js", "CheatSheet.md", "ajaxos\\registry.py", ""]:
        assert viewer.get("/api/cheatsheet/code", params={"path": bad}).status_code == 404, bad


def test_code_viewer_needs_sign_in(app):
    """Nobody signed out can read code through it."""
    from fastapi.testclient import TestClient
    with TestClient(app) as anon:
        assert anon.get("/api/cheatsheet/code", params={"path": "ajaxos/registry.py"}).status_code == 401


def test_builder_and_viewer_agree_on_the_file_list():
    """Every file the CheatSheet indexes is one the server's code viewer may hand out."""
    from ajaxos.api.cheatsheet import allowed_files
    data = json.loads(cs.OUT_JSON.read_text(encoding="utf-8"))
    assert set(data["files"]) <= allowed_files()
