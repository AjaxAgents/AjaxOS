"""The web server: wires every piece together and serves the website.

ELI5: `create_app()` builds the server. It
  1. makes sure the database tables exist (and fills in demo data if asked),
  2. plugs in every group of API routes (auth, projects, schedule, ...),
  3. serves the website files (HTML/CSS/JS) from ajaxos/static/,
  4. adds a few safety rules to every response (see `security_headers`).
Run it with `python -m ajaxos` (see __main__.py) and open http://127.0.0.1:8800.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from . import __version__
from .api import admin, auth, bigquery, cheatsheet, cmic, field, financials, meta, pm, projects, reports, schedule, scorecard, underbilling
from .api import health as submittal_health
from .config import PACKAGE_DIR, settings
from .db import engine, init_db

STATIC_DIR = PACKAGE_DIR / "static"
log = logging.getLogger("ajaxos")
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Content-Security-Policy: the browser may only run scripts and load files that come from
# this server. Even if someone slipped HTML into a record, it couldn't load outside code.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
)
SECURITY_HEADERS = [
    (b"content-security-policy", CSP.encode()),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"same-origin"),
    (b"x-frame-options", b"DENY"),
]


class SecurityMiddleware:
    """Two safety rules applied to every request.

    ELI5:
    1. CSRF guard - a change (POST/PUT/PATCH/DELETE) to the API must carry the header
       "X-AjaxOS: 1". Our own page always sends it; another website can't add custom headers
       to a request without our permission, so it can't trick your browser into making changes.
    2. Every response gets security headers (the CSP above, no framing, no sniffing). API
       answers are marked "don't cache"; the website's own files are marked "check with the
       server before reusing" (no-cache), so after an update nobody runs a mix of old and new
       files. Unchanged files come back as a tiny "not modified", so this costs almost nothing.

    Written as a plain ASGI middleware (no background threads or task groups) so it behaves
    the same on a server and in the in-browser preview build.
    """

    def __init__(self, app):
        """Wrap the app: every request passes through this guard first."""
        self.app = app

    async def __call__(self, scope, receive, send):
        """For each request: refuse changes to the API that lack the X-AjaxOS: 1 header (stops other websites making your
        browser act for you), then add the safety headers (content security policy, no-sniff, caching rules) to every
        reply."""
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        is_api = path.startswith("/api/")
        headers = dict(scope.get("headers") or [])
        if scope["method"] in UNSAFE_METHODS and is_api and headers.get(b"x-ajaxos") != b"1":
            body = b'{"detail":"Missing request header."}'
            await send({"type": "http.response.start", "status": 400,
                        "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), *SECURITY_HEADERS]})
            await send({"type": "http.response.body", "body": body})
            return

        async def send_with_headers(message):
            """Add the safety headers as the reply goes out, plus a caching rule: API answers are never stored, website
            files are re-checked each visit."""
            if message["type"] == "http.response.start":
                extra = list(SECURITY_HEADERS)
                if not any(k.lower() == b"cache-control" for k, _ in message.get("headers", [])):
                    extra.append((b"cache-control", b"no-store" if is_api else b"no-cache"))
                message = {**message, "headers": [*message.get("headers", []), *extra]}
            await send(message)

        await self.app(scope, receive, send_with_headers)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Runs once when the server starts: build tables, then either add demo data (demo mode, and only into a demo
    database - rule ACC-6) or make sure the named administrators exist (live mode)."""
    init_db()
    from .services.accounts import ensure_admins, is_demo_database

    with Session(engine) as db:
        if settings.demo_mode:
            from .services.demo_cmic import ensure_demo_cmic
            from .services.seed import demo_emails, ensure_demo_guest, move_demo_emails, seed_demo

            if is_demo_database(db, demo_emails()):
                move_demo_emails(db)  # demo people from before the switch to the .example domain
                seed_demo(db)
                ensure_demo_cmic(db)  # also fills databases made before the CMiC export store existed
                ensure_demo_guest(db)  # the outside-company account that can't see CMiC data
            else:
                log.warning("Demo mode is on but this database holds real accounts, so no demo data was added.")
        else:
            ensure_admins(db)
    yield


def create_app(serve_website: bool = True) -> FastAPI:
    """Build the app. `serve_website=False` gives just the API (the browser preview serves the page itself)."""
    app = FastAPI(title="AjaxOS", version=__version__, lifespan=lifespan,
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")
    app.add_middleware(SecurityMiddleware)

    for module in (auth, meta, projects, schedule, pm, submittal_health, field, financials, underbilling, cmic, reports, scorecard, bigquery, admin, cheatsheet):
        app.include_router(module.router)

    @app.get("/api/health", include_in_schema=False)
    def health() -> dict:
        """A tiny 'are you alive?' answer for uptime checks and the deployment platform."""
        return {"ok": True, "version": __version__}

    if serve_website:
        app.mount("/static", StaticFiles(directory=STATIC_DIR, check_dir=False), name="static")

        @app.get("/", include_in_schema=False)
        def index() -> FileResponse:
            """The whole website is one page; JavaScript swaps the content as you click around."""
            return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
