"""Build the browser preview of AjaxOS: a folder of static files that runs the whole app in a web page.

ELI5: some people can't install Python (locked-down laptops). This script packs AjaxOS so a
browser can run it by itself:
  build/preview/
    index.html, boot.js      the loading screen and the start-up code (from preview/)
    static/                  the normal AjaxOS website files, unchanged
    app.json                 the AjaxOS Python code (+ SQLModel) as plain text, one entry per file
    manifest.json            versions, where to get Python from, and download sizes (progress bar)
Put that folder on ANY static web host (a claude.ai artifact, SharePoint, an S3 bucket, GitHub
Pages...) and open index.html. No server-side code runs.

Python itself (Pyodide) and its libraries (FastAPI, Pydantic, SQLAlchemy...) load from the
official Pyodide CDN by default. Hosts that can serve .zip/.whl files can carry their own copy
instead: add --self-contained (useful where the CDN is blocked).

Usage:  python scripts/build_preview.py [--self-contained]
Needs internet access to cdn.jsdelivr.net and pypi.org (downloads are cached in build/cache).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYODIDE_VERSION = "314.0.8"  # pinned: the wheels below are built for exactly this version
CDN = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
CORE_FILES = ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
TOP_PACKAGES = ["fastapi", "sqlalchemy", "pydantic"]  # everything else comes in as their dependencies
SQLMODEL = ("sqlmodel", "0.0.50")  # pure Python, not in the Pyodide distribution: taken from PyPI


def fetch(url: str, dest: Path) -> Path:
    """Download once into the cache; later builds reuse the file."""
    if not dest.exists():
        print(f"  downloading {url}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            dest.write_bytes(r.read())
    return dest


def resolve(lock: dict, names: list[str]) -> list[str]:
    """Every Pyodide package needed by `names`, following dependencies."""
    pk = lock["packages"]
    seen: list[str] = []
    stack = list(names)
    while stack:
        n = stack.pop().lower().replace("_", "-")
        if n in seen:
            continue
        seen.append(n)
        stack.extend(pk[n].get("depends", []))
    return seen


def sqlmodel_wheel(cache: Path) -> Path:
    name, version = SQLMODEL
    meta = json.loads(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60).read())
    url = next(u["url"] for u in meta["urls"] if u["filename"].endswith("py3-none-any.whl"))
    return fetch(url, cache / Path(url).name)


def app_files(sqlmodel_whl: Path) -> dict[str, str]:
    """Every Python file the browser needs, as {path: source}: ajaxos (minus the website), the bridge, SQLModel."""
    files = {f.relative_to(ROOT).as_posix(): f.read_text(encoding="utf-8") for f in sorted((ROOT / "ajaxos").rglob("*.py"))}
    files["ajaxos_preview_bridge.py"] = (ROOT / "preview" / "bridge.py").read_text(encoding="utf-8")
    with zipfile.ZipFile(sqlmodel_whl) as w:
        for n in w.namelist():
            if n.startswith("sqlmodel/") and n.endswith(".py"):
                files[n] = w.read(n).decode("utf-8")
    return files


def build(out: Path, cache: Path, self_contained: bool) -> None:
    print(f"Building the AjaxOS browser preview into {out}")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # Python for the browser: always downloaded (to check it and to know its size for the
    # progress bar); copied into the output only with --self-contained.
    sizes = 0
    for f in CORE_FILES:
        sizes += fetch(CDN + f, cache / f).stat().st_size
    lock = json.loads((cache / "pyodide-lock.json").read_text())
    packages = resolve(lock, TOP_PACKAGES)
    wheels = []
    for n in packages:
        info = lock["packages"][n]
        wheel = fetch(CDN + info["file_name"], cache / info["file_name"])
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != info["sha256"]:
            raise SystemExit(f"Checksum mismatch for {info['file_name']} - delete build/cache and retry.")
        sizes += wheel.stat().st_size
        wheels.append(wheel)
    if self_contained:
        (out / "pyodide").mkdir()
        for f in [*(cache / c for c in CORE_FILES), *wheels]:
            shutil.copyfile(f, out / "pyodide" / f.name)

    app = json.dumps({"files": app_files(sqlmodel_wheel(cache))})
    (out / "app.json").write_text(app, encoding="utf-8")
    sizes += len(app.encode())

    # The website itself, unchanged, plus the preview's own page and start-up code.
    shutil.copytree(ROOT / "ajaxos" / "static", out / "static", ignore=shutil.ignore_patterns("index.html"))
    shutil.copyfile(ROOT / "preview" / "index.html", out / "index.html")
    shutil.copyfile(ROOT / "preview" / "boot.js", out / "boot.js")
    (out / "manifest.json").write_text(json.dumps({
        "pyodide": PYODIDE_VERSION, "pyodide_base": "pyodide/" if self_contained else CDN,
        "packages": packages, "total_bytes": sizes,
    }, indent=1))
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"Done: {len(files)} files, {sum(p.stat().st_size for p in files) / 1048576:.1f} MB "
          f"({'Python bundled' if self_contained else 'Python from the Pyodide CDN'}). Serve the folder and open index.html.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "preview")
    ap.add_argument("--cache", type=Path, default=ROOT / "build" / "cache")
    ap.add_argument("--self-contained", action="store_true", help="copy Python into the output instead of using the CDN")
    a = ap.parse_args()
    build(a.out, a.cache, a.self_contained)
