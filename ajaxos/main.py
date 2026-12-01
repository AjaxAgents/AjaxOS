"""The web server: wires every piece together and serves the website.

ELI5: `create_app()` builds the server. It
  1. makes sure the database tables exist (and fills in demo data if asked),
  2. plugs in every group of API routes (auth, projects, schedule, ...),
  3. serves the website files (HTML/CSS/JS) from ajaxos/static/,
  4. adds a few safety rules to every response (see `security_headers`).
Run it with `python -m ajaxos` (see __main__.py) and open http://127.0.0.1:8800.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from . import __version__
from .api import admin, auth, field, financials, meta, pm, projects, reports, schedule
from .config import PACKAGE_DIR, settings
from .db import engine, init_db

STATIC_DIR = PACKAGE_DIR / "static"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Content-Security-Policy: the browser may only run scripts and load files that come from
# this server. Even if someone slipped HTML into a record, it couldn't load outside code.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Runs once when the server starts: build tables, add demo data if the database is empty."""
    init_db()
    if settings.demo_mode:
        from .services.seed import seed_demo

        with Session(engine) as db:
            seed_demo(db)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="AjaxOS", version=__version__, lifespan=lifespan,
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        # CSRF guard: changes must come from our own page, which always sends this header.
        # Another website can't add custom headers to a request without our permission.
        if request.method in UNSAFE_METHODS and request.url.path.startswith("/api/") and request.headers.get("x-ajaxos") != "1":
            return JSONResponse({"detail": "Missing request header."}, status_code=400)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    for module in (auth, meta, projects, schedule, pm, field, financials, reports, admin):
        app.include_router(module.router)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        """The whole website is one page; JavaScript swaps the content as you click around."""
        return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

    @app.get("/api/health", include_in_schema=False)
    def health() -> dict:
        return {"ok": True, "version": __version__}

    return app


app = create_app()
