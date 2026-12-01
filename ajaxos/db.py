"""Database plumbing: open the database, create the tables, hand out sessions.

ELI5: The database is AjaxOS's filing cabinet. `engine` is the key to the cabinet,
`init_db()` builds the drawers (tables) the first time we run, and `get_session()`
lends a piece of code a "session" - a short visit to the cabinet - that is closed
again automatically when the code is done.
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from .config import settings

_is_sqlite = settings.database_url.startswith("sqlite")

if _is_sqlite:
    # Make sure the folder for the SQLite file exists (e.g. ./data/).
    Path(settings.database_url.replace("sqlite:///", "")).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.database_url,
    # SQLite normally refuses to be used from more than one thread; the web server
    # uses several, and SQLModel sessions keep that safe, so we lift the restriction.
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)

if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _record) -> None:  # pragma: no cover - tiny glue
        """Turn on foreign keys and write-ahead logging (faster, safer SQLite)."""
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()


def init_db() -> None:
    """Create every table described in models.py that does not exist yet."""
    from . import models  # noqa: F401  (importing registers the tables)

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: lend a request one database session, then close it."""
    with Session(engine) as session:
        yield session
