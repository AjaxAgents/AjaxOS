"""Database plumbing: open the database, create the tables, hand out sessions.

ELI5: The database is AjaxOS's filing cabinet. `engine` is the key to the cabinet,
`init_db()` builds the drawers (tables) the first time we run, and `get_session()`
lends a piece of code a "session" - a short visit to the cabinet - that is closed
again automatically when the code is done.
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import event, inspect, text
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
        """Turn on foreign keys and pick the journal mode (write-ahead logging by default; DELETE on network shares)."""
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute(f"PRAGMA journal_mode={settings.sqlite_journal}")  # one of config.SQLITE_JOURNAL_MODES
        cur.close()


def init_db() -> None:
    """Create every table described in models.py that does not exist yet, and add any new columns."""
    from . import models  # noqa: F401  (importing registers the tables)

    SQLModel.metadata.create_all(engine)
    add_missing_columns(engine)


def add_missing_columns(eng) -> list[str]:
    """Add columns that models.py has but an existing database doesn't (a tiny, add-only migration).

    ELI5: when a new field is added to a model, databases made before that day don't have the
    column yet. This adds it, filled with the field's default for existing rows. It only ever
    ADDS columns - it never changes or removes one - so it can't lose data. Returns what it added.
    """
    added = []
    insp = inspect(eng)
    with eng.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in have:
                    continue
                ddl = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col.type.compile(dialect=eng.dialect)}'
                default = col.default.arg if col.default is not None and not callable(col.default.arg) else None
                literal = col.type.literal_processor(dialect=eng.dialect) if default is not None else None
                if literal is not None:
                    ddl += f" DEFAULT {literal(default)}"
                conn.execute(text(ddl))
                added.append(f"{table.name}.{col.name}")
    return added


def get_session() -> Iterator[Session]:
    """FastAPI dependency: lend a request one database session, then close it."""
    with Session(engine) as session:
        yield session
