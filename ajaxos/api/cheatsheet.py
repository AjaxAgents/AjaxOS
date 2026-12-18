"""The CheatSheet's code viewer: hands the CheatSheet page the text of AjaxOS's own source files.

ELI5: the CheatSheet page explains the code and shows the code beside the explanation. When it needs a
file it asks here. This only hands out files on a fixed list - the ones the CheatSheet covers, found
with the patterns in SOURCE_GLOBS - and the request must match one of them exactly. So nobody can ask
for anything else on the server (no "../" tricks, no .env, no database). The repository is public
anyway; this just saves a trip to GitHub and works inside the browser preview too.

scripts/cheatsheet.py uses these same patterns, so the page and the generator always agree on the list.
"""
from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from ..config import REPO_DIR
from ..models import User
from ..security import require

router = APIRouter(prefix="/api/cheatsheet", tags=["cheatsheet"])

# The code the CheatSheet indexes function by function (generated icons.js is left out).
CODE_GLOBS = ("ajaxos/**/*.py", "ajaxos/static/js/**/*.js", "preview/*.py", "preview/*.js", "scripts/*.py", "tests/*.py")
SKIP = frozenset({"ajaxos/static/js/ui/icons.js"})
# Other files a chapter may point at as a whole (styles, pages, docs, build files). Never .env itself.
OTHER_GLOBS = ("ajaxos/static/css/*.css", "ajaxos/static/index.html", "preview/index.html", "docs/*.md", "*.md", "Dockerfile",
               ".env.example", ".github/workflows/*.yml", "deploy/azure/*", "pyproject.toml", "requirements*.txt", "start.bat", "start.sh")
SOURCE_GLOBS = CODE_GLOBS + OTHER_GLOBS
MAX_FILE_BYTES = 1_000_000


@lru_cache(maxsize=1)
def allowed_files() -> frozenset[str]:
    """Every file the CheatSheet may show, as repo-relative paths ('ajaxos/registry.py'). Worked out once."""
    found = set()
    for pattern in SOURCE_GLOBS:
        for p in REPO_DIR.glob(pattern):
            rel = p.relative_to(REPO_DIR).as_posix()
            if p.is_file() and rel not in SKIP and not rel.startswith(("build/", "data/", ".venv/")) and rel != "CheatSheet.md":
                found.add(rel)
    return frozenset(found)


@router.get("/code")
def code(path: str, user: User = Depends(require("cheatsheet"))) -> dict:
    """The text of one source file the CheatSheet links to. Anything not on the list is 'not found'."""
    if path not in allowed_files():
        raise HTTPException(404, "That file isn't part of the CheatSheet on this server. Open it on GitHub instead.")
    f = (REPO_DIR / path).resolve()
    if not f.is_relative_to(REPO_DIR.resolve()) or f.stat().st_size > MAX_FILE_BYTES:  # belt and braces
        raise HTTPException(404, "That file can't be shown here.")
    return {"path": path, "text": f.read_text(encoding="utf-8")}
