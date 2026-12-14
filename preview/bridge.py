"""The in-browser preview: run the real AjaxOS server inside a web page.

ELI5: normally the website (in your browser) talks to the AjaxOS server (Python, on a
computer somewhere) over the network. When nobody can install Python - say, on a locked-down
company laptop - this file lets the SAME Python code run inside the browser tab instead,
using Pyodide (Python compiled to WebAssembly). The page hands each "API request" to
`request()` below, which feeds it straight into the FastAPI app and hands the answer back.
No network, no server, nothing installed.

What's different from a real server:
- Data lives in the browser (a SQLite file in memory, saved to the browser's storage when it
  can be), so each person's preview is their own. "Reset demo data" starts over.
- Pyodide has no threads, so FastAPI's "run this in a thread pool" is replaced with "just
  run it" (see `_run_inline`). Every route is quick, so nothing visible changes.
- Connectors can't reach Procore/P6/CMiC from here; they report "not configured", as in demo mode.

This file is loaded by preview/boot.js. It is NOT used by the normal server.
"""
from __future__ import annotations

import json
import os

# ---- settings must be in place before any ajaxos module reads them -------------------------
os.environ.setdefault("AJAXOS_DATABASE_URL", "sqlite:////persist/ajaxos.db")
os.environ["AJAXOS_DEMO_MODE"] = "1"
os.environ.setdefault("AJAXOS_SECRET_KEY", "browser-preview")

# ---- no threads in the browser: run "threadpool" work inline --------------------------------
import anyio.to_thread  # noqa: E402


async def _run_inline(func, *args, abandon_on_cancel=False, cancellable=None, limiter=None):
    """In the browser there are no threads, so 'run this in a worker thread' just runs it right away."""
    return func(*args)


anyio.to_thread.run_sync = _run_inline

# ---- password hashing ----------------------------------------------------------------------
# The browser build of Python has no OpenSSL, so hashlib.scrypt / pbkdf2_hmac don't exist.
# The preview only ever holds the fictional demo accounts, so a small pure-Python PBKDF2 is
# plenty here. (The real server keeps using scrypt - this swap happens only in the browser.)
import hashlib  # noqa: E402
import hmac  # noqa: E402

from ajaxos import security  # noqa: E402

if not hasattr(hashlib, "scrypt"):  # pragma: no cover - depends on the Python build
    import base64

    _ITERATIONS = 2_000

    def _pbkdf2_sha256(password: bytes, salt: bytes, iterations: int) -> bytes:
        """PBKDF2-HMAC-SHA256, one 32-byte block (RFC 8018), using only hmac + sha256."""
        mac = hmac.new(password, digestmod=hashlib.sha256)

        def prf(data: bytes) -> bytes:
            m = mac.copy()
            m.update(data)
            return m.digest()

        u = prf(salt + b"\x00\x00\x00\x01")
        acc = int.from_bytes(u, "big")
        for _ in range(iterations - 1):
            u = prf(u)
            acc ^= int.from_bytes(u, "big")
        return acc.to_bytes(32, "big")

    def _hash(password: str) -> str:
        salt = os.urandom(16)
        dk = _pbkdf2_sha256(password.encode(), salt, _ITERATIONS)
        return f"pbkdf2${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"

    def _verify(password: str, stored: str) -> bool:
        try:
            _, salt_b64, dk_b64 = stored.split("$")
            dk = _pbkdf2_sha256(password.encode(), base64.b64decode(salt_b64), _ITERATIONS)
            return hmac.compare_digest(dk, base64.b64decode(dk_b64))
        except Exception:
            return False

    security.hash_password, security.verify_password = _hash, _verify
    import ajaxos.api.auth as _auth_api  # these modules imported the originals by name
    import ajaxos.services.seed as _seed

    _auth_api.verify_password = _verify
    _seed.hash_password = _hash

from sqlmodel import Session  # noqa: E402

from ajaxos.db import engine, init_db  # noqa: E402
from ajaxos.main import create_app  # noqa: E402
from ajaxos.services.seed import seed_demo  # noqa: E402

app = create_app(serve_website=False)
_cookies: dict[str, str] = {}


def start() -> str:
    """Create the tables and the demo data (only if the database is empty). Returns a status line."""
    init_db()
    from ajaxos.services.demo_cmic import ensure_demo_cmic
    from ajaxos.services.seed import ensure_demo_guest

    with Session(engine) as db:
        created = seed_demo(db)
        ensure_demo_cmic(db)  # also fills browsers whose saved database predates the CMiC export store
        ensure_demo_guest(db)  # the outside-company account that can't see CMiC data
    return "seeded" if created else "existing"


async def request(method: str, path: str, body: str | None = None) -> str:
    """Run one API request through the FastAPI app and return {status, json, body} as JSON text."""
    path_only, _, query = path.partition("?")
    headers = [(b"x-ajaxos", b"1"), (b"host", b"preview.ajaxos")]
    if body is not None:
        headers.append((b"content-type", b"application/json"))
    if _cookies:
        headers.append((b"cookie", "; ".join(f"{k}={v}" for k, v in _cookies.items()).encode()))
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method.upper(),
        "scheme": "http", "path": path_only, "raw_path": path_only.encode(), "query_string": query.encode(),
        "root_path": "", "headers": headers, "client": ("127.0.0.1", 0), "server": ("preview.ajaxos", 80),
    }
    payload = (body or "").encode()
    sent = False

    async def receive():
        """Hand the app the request body once, then say the browser hung up."""
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    status, out_headers, chunks = 500, [], []

    async def send(message):
        """Collect the app's reply: its status and headers first, then the body in pieces."""
        nonlocal status, out_headers
        if message["type"] == "http.response.start":
            status, out_headers = message["status"], message.get("headers", [])
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)

    content_type = ""
    for k, v in out_headers:
        name = k.decode().lower()
        if name == "content-type":
            content_type = v.decode()
        elif name == "set-cookie":
            _remember_cookie(v.decode())
    text = b"".join(chunks).decode("utf-8", "replace")
    return json.dumps({"status": status, "json": "application/json" in content_type, "body": text})


def _remember_cookie(header: str) -> None:
    """Keep the sign-in cookie the way a browser would (forget it when the server deletes it)."""
    first, *attrs = [p.strip() for p in header.split(";")]
    name, _, value = first.partition("=")
    expired = any(a.lower().startswith("max-age=0") for a in attrs) or value in ("", '""')
    if expired:
        _cookies.pop(name, None)
    else:
        _cookies[name] = value
