"""Tests for the browser-preview build's archive unpacking.

ELI5: some web hosts refuse to serve .zip/.whl files, so the build stores each archive "unpacked"
(text files in one JSON, compiled WebAssembly parts as separate .wasm files) and the browser zips
them back together. These tests check that unpacking keeps every file exactly, so nothing is lost
on the way.
"""

import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_preview", ROOT / "scripts" / "build_preview.py")
build_preview = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_preview)

WASM = b"\0asm\x01\0\0\0" + bytes(range(256))


def _make_wheel(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


def test_unpack_keeps_text_and_wasm_exactly(tmp_path):
    members = {
        "pkg/__init__.py": "print('héllo')\n".encode(),
        "pkg/empty.typed": b"",
        "pkg/_speedups.cpython-314-wasm32-emscripten.so": WASM,
        "pkg-1.0.dist-info/METADATA": b"Name: pkg\n",
        "pkg/stubs.pyi": b"def f() -> int: ...\n",  # type stubs are dropped: not needed to run
    }
    wheel = _make_wheel(tmp_path / "pkg-1.0-py3-none-any.whl", members)
    dest = tmp_path / "out"
    dest.mkdir()

    name, size = build_preview.unpack_archive(wheel, dest)

    assert name == "unpacked/pkg-1.0-py3-none-any.whl.json"
    unpacked = json.loads((dest / "pkg-1.0-py3-none-any.whl.json").read_text(encoding="utf-8"))
    rebuilt = {k: v.encode() for k, v in unpacked["text"].items()}
    rebuilt.update({k: (dest / Path(v).name).read_bytes() for k, v in unpacked["wasm"].items()})
    expected = {k: v for k, v in members.items() if not k.endswith(".pyi")}
    assert rebuilt == expected
    assert size > 0


def test_unpack_refuses_unknown_binaries(tmp_path):
    # A new package shipping some other binary file must fail the build loudly, not ship broken.
    wheel = _make_wheel(tmp_path / "bin-1.0-py3-none-any.whl", {"bin/data.bin": b"\xff\xfe\x00\x81"})
    with pytest.raises(UnicodeDecodeError):
        build_preview.unpack_archive(wheel, tmp_path)
