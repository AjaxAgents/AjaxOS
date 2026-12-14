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

Python itself (Pyodide) and its libraries (FastAPI, Pydantic, SQLAlchemy...) are bundled in
pyodide/, so the page needs nothing from the internet. Some hosts (claude.ai artifacts among
them) won't serve .zip/.whl archives, so every archive is stored UNPACKED: its text files
(Python source) in one .json file and its compiled parts as .wasm files. boot.js puts each
archive back together in the browser before handing it to Pyodide.
  pyodide/unpacked/<archive>.json   {"text": {path: source}, "wasm": {path: "<file>.wasm"}}

--cdn makes a much smaller folder that loads Python from the official Pyodide CDN instead -
only for hosts whose security policy lets a page download from cdn.jsdelivr.net.

Usage:  python scripts/build_preview.py [--cdn]
Needs internet access to cdn.jsdelivr.net and pypi.org (downloads are cached in build/cache).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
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
    """Download SQLModel from PyPI (it isn't in Pyodide's own package list) - cached after the first time."""
    name, version = SQLMODEL
    meta = json.loads(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60).read())
    url = next(u["url"] for u in meta["urls"] if u["filename"].endswith("py3-none-any.whl"))
    return fetch(url, cache / Path(url).name)


def app_files(sqlmodel_whl: Path) -> dict[str, str]:
    """Every file the browser's Python needs, as {path: source}: ajaxos (minus the website), the bridge, SQLModel,
    and the non-website files the CheatSheet can show."""
    files = {f.relative_to(ROOT).as_posix(): f.read_text(encoding="utf-8") for f in sorted((ROOT / "ajaxos").rglob("*.py"))}
    files["ajaxos_preview_bridge.py"] = (ROOT / "preview" / "bridge.py").read_text(encoding="utf-8")
    # The CheatSheet's code viewer reads files from disk; the website files are served by the host already,
    # so add only the other files it may show (tests, scripts, docs...).
    sys.path.insert(0, str(ROOT))
    from ajaxos.api.cheatsheet import allowed_files  # noqa: PLC0415
    for rel in sorted(allowed_files()):
        if not rel.startswith("ajaxos/"):
            files.setdefault(rel, (ROOT / rel).read_text(encoding="utf-8"))
    with zipfile.ZipFile(sqlmodel_whl) as w:
        for n in w.namelist():
            if n.startswith("sqlmodel/") and n.endswith(".py"):
                files[n] = w.read(n).decode("utf-8")
    return files


def unpack_archive(archive: Path, dest: Path) -> tuple[str, int]:
    """Store one .zip/.whl as {text files -> one JSON} + {wasm files -> .wasm files}. Returns (json name, bytes)."""
    text: dict[str, str] = {}
    wasm: dict[str, str] = {}
    written = 0
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir() or info.filename.endswith(".pyi"):  # type stubs aren't needed to run
                continue
            data = z.read(info)
            if data[:4] == b"\0asm":  # a compiled WebAssembly module (".so" built for the browser)
                name = f"{archive.name}.{len(wasm)}.wasm"
                (dest / name).write_bytes(data)
                wasm[info.filename] = f"unpacked/{name}"
                written += len(data)
            else:
                text[info.filename] = data.decode("utf-8")  # raises if a new package ships other binaries
    body = json.dumps({"text": text, "wasm": wasm}, ensure_ascii=False).encode("utf-8")
    (dest / f"{archive.name}.json").write_bytes(body)
    return f"unpacked/{archive.name}.json", written + len(body)


def build(out: Path, cache: Path, use_cdn: bool) -> None:
    """Make the whole build/preview folder: Python for the browser, AjaxOS's code as app.json, the website files, and a
    version stamp so browsers pick up changes."""
    print(f"Building the AjaxOS browser preview into {out}")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # Python for the browser, and the libraries AjaxOS needs (checked against Pyodide's own checksums).
    for f in CORE_FILES:
        fetch(CDN + f, cache / f)
    lock = json.loads((cache / "pyodide-lock.json").read_text())
    packages = resolve(lock, TOP_PACKAGES)
    wheels = []
    for n in packages:
        info = lock["packages"][n]
        wheel = fetch(CDN + info["file_name"], cache / info["file_name"])
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != info["sha256"]:
            raise SystemExit(f"Checksum mismatch for {info['file_name']} - delete build/cache and retry.")
        wheels.append(wheel)

    total = 0
    archives: dict[str, str] = {}
    if use_cdn:
        total = sum((cache / f).stat().st_size for f in CORE_FILES) + sum(w.stat().st_size for w in wheels)
    else:
        py_dir = out / "pyodide"
        (py_dir / "unpacked").mkdir(parents=True)
        for f in CORE_FILES:
            if f.endswith(".zip"):
                continue
            shutil.copyfile(cache / f, py_dir / f)
            if f not in ("pyodide.js", "pyodide.asm.mjs"):  # loaded as scripts, not counted by the progress bar
                total += (py_dir / f).stat().st_size
        for archive in [cache / "python_stdlib.zip", *wheels]:
            name, size = unpack_archive(archive, py_dir / "unpacked")
            archives[archive.name] = name
            total += size

    app = json.dumps({"files": app_files(sqlmodel_wheel(cache))})
    (out / "app.json").write_text(app, encoding="utf-8")
    total += len(app.encode())

    # The website itself, unchanged, plus the preview's own page and start-up code.
    shutil.copytree(ROOT / "ajaxos" / "static", out / "static", ignore=shutil.ignore_patterns("index.html"))
    shutil.copyfile(ROOT / "preview" / "boot.js", out / "boot.js")

    # A version stamp for this build's own files. Hosts may let browsers reuse old copies, so the
    # page asks for ?v=<stamp> URLs and boot.js refreshes the website's modules when it changes.
    stamp = hashlib.sha256()
    for f in sorted([out / "app.json", out / "boot.js", *(p for p in (out / "static").rglob("*") if p.is_file())]):
        stamp.update(f.relative_to(out).as_posix().encode() + hashlib.sha256(f.read_bytes()).digest())
    version = stamp.hexdigest()[:12]
    page = (ROOT / "preview" / "index.html").read_text(encoding="utf-8")
    for ref in ("boot.js", "static/js/theme-boot.js", *(f"static/css/{c.name}" for c in (out / "static" / "css").glob("*.css"))):
        page = page.replace(f'"{ref}"', f'"{ref}?v={version}"')
    (out / "index.html").write_text(page, encoding="utf-8")
    static_files = sorted(p.relative_to(out).as_posix() for p in (out / "static").rglob("*") if p.suffix in (".js", ".css"))
    # A fingerprint of Python's files: the browser keeps its saved copy until this changes.
    digest = hashlib.sha256()
    for f in sorted(p for p in (out / "pyodide").rglob("*") if p.is_file()) if not use_cdn else []:
        digest.update(f.name.encode() + hashlib.sha256(f.read_bytes()).digest())
    (out / "manifest.json").write_text(json.dumps({
        "pyodide": PYODIDE_VERSION, "pyodide_base": CDN if use_cdn else "pyodide/",
        "build": digest.hexdigest()[:12] if not use_cdn else "",
        "packages": packages, "archives": archives, "total_bytes": total,
        "app_version": version, "static_files": static_files,
    }, indent=1))
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"Done: {len(files)} files, {sum(p.stat().st_size for p in files) / 1048576:.1f} MB "
          f"({'Python from the Pyodide CDN' if use_cdn else 'Python bundled, no archives'}). Serve the folder and open index.html.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "preview")
    ap.add_argument("--cache", type=Path, default=ROOT / "build" / "cache")
    ap.add_argument("--cdn", action="store_true", help="load Python from the Pyodide CDN instead of bundling it")
    a = ap.parse_args()
    build(a.out, a.cache, a.cdn)
