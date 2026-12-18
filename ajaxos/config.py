"""Settings: every knob AjaxOS reads from the outside world lives here.

ELI5: Instead of sprinkling passwords, file paths and on/off switches all over the
code, we read them once, here, from "environment variables" (named values the
computer hands to a program when it starts). A `.env` file next to the code can
hold them during development. Nothing secret is ever written into the code itself.

To see every setting with a short explanation, read `.env.example` in the repo root.
"""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

# The folder that holds this file (ajaxos/) and the repository root above it.
PACKAGE_DIR = Path(__file__).resolve().parent
REPO_DIR = PACKAGE_DIR.parent


def _load_dotenv() -> None:
    """Read KEY=value lines from a `.env` file into the environment, if one exists.

    ELI5: this is a tiny home-made version of the popular `python-dotenv` package so we
    need one fewer dependency. Values already set in the real environment win.
    """
    env_file = REPO_DIR / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


SQLITE_JOURNAL_MODES = ("WAL", "DELETE", "TRUNCATE", "PERSIST", "MEMORY")


def _journal_mode(value: str) -> str:
    """The SQLite journal mode from AJAXOS_SQLITE_JOURNAL, refusing anything that isn't one of SQLite's own modes
    (it goes into a PRAGMA, so only known words may pass)."""
    mode = value.strip().upper()
    if mode not in SQLITE_JOURNAL_MODES:
        raise ValueError(f"AJAXOS_SQLITE_JOURNAL must be one of {', '.join(SQLITE_JOURNAL_MODES)} (got {value!r}).")
    return mode


def _flag(name: str, default: bool) -> bool:
    """Read an on/off setting. "1", "true", "yes" and "on" all mean on."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


# The made-up company domain every demo account uses. ".example" is reserved for examples (RFC 2606), so it can never
# be anyone's real address - unlike the company's own domains, which real people use.
DEMO_EMAIL_DOMAIN = "ajax.example"


def _domains(raw: str) -> tuple[str, ...]:
    """A comma-separated list of email domains, cleaned up ("@Ajax.com, x.org" -> ("ajax.com", "x.org"))."""
    return tuple(d.strip().lower().lstrip("@") for d in raw.split(",") if d.strip())


def _https(raw: str) -> str:
    """An https:// address without a trailing slash, or "" for anything else (so a typo can't make an odd link)."""
    url = raw.strip().rstrip("/")
    return url if url.startswith("https://") and " " not in url and len(url) < 300 else ""


def _emails(raw: str) -> tuple[str, ...]:
    """A comma-separated list of email addresses, lower-cased; anything without an @ is dropped."""
    return tuple(e.strip().lower() for e in raw.split(",") if "@" in e)


@dataclass(frozen=True)
class Settings:
    """Every setting AjaxOS reads at start-up, each from an environment variable with a safe default (database, secret
    key, demo mode, connector credentials, BigQuery limits, company email domains). Nothing secret lives in the code."""
    # Where the database lives. SQLite (a single file) is the default so anyone can
    # run AjaxOS on a laptop; point this at Postgres/Azure SQL for production.
    database_url: str = field(
        default_factory=lambda: os.environ.get(
            "AJAXOS_DATABASE_URL", f"sqlite:///{(REPO_DIR / 'data' / 'ajaxos.db').as_posix()}"
        )
    )
    # How SQLite keeps its journal. WAL (write-ahead log) is fastest on a normal disk, but it needs shared memory,
    # which network drives (an Azure Files share) can't provide; there use DELETE. Only SQLite's own modes are allowed.
    sqlite_journal: str = field(default_factory=lambda: _journal_mode(os.environ.get("AJAXOS_SQLITE_JOURNAL", "WAL")))
    # Secret used to sign login cookies. If none is configured we invent one each
    # start-up, which simply means everyone has to sign in again after a restart.
    secret_key: str = field(default_factory=lambda: os.environ.get("AJAXOS_SECRET_KEY") or secrets.token_urlsafe(32))
    # Demo mode fills the database with made-up projects so the site can be shown
    # without any real Procore / P6 / CMiC connection. Turn it off in production ("live mode"):
    # then nothing made-up is added, and tools whose system isn't connected yet say so.
    demo_mode: bool = field(default_factory=lambda: _flag("AJAXOS_DEMO_MODE", True))
    # Address and port the web server listens on.
    host: str = field(default_factory=lambda: os.environ.get("AJAXOS_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.environ.get("AJAXOS_PORT", "8800")))
    # How long a login lasts before you are asked to sign in again (hours).
    session_hours: int = field(default_factory=lambda: int(os.environ.get("AJAXOS_SESSION_HOURS", "12")))
    # Mark cookies "secure" (HTTPS only). Must be on when deployed behind HTTPS.
    secure_cookies: bool = field(default_factory=lambda: _flag("AJAXOS_SECURE_COOKIES", False))

    # ---- Connector credentials. Blank means "not connected": demo mode shows made-up data instead, and with demo mode
    # off the tools that system feeds show as "to be implemented" (registry.tool_status). ----
    procore_client_id: str = field(default_factory=lambda: os.environ.get("PROCORE_CLIENT_ID", ""))
    procore_client_secret: str = field(default_factory=lambda: os.environ.get("PROCORE_CLIENT_SECRET", ""))
    procore_company_id: str = field(default_factory=lambda: os.environ.get("PROCORE_COMPANY_ID", ""))
    procore_base_url: str = field(default_factory=lambda: os.environ.get("PROCORE_BASE_URL", "https://api.procore.com"))

    p6_base_url: str = field(default_factory=lambda: os.environ.get("P6_BASE_URL", ""))
    p6_username: str = field(default_factory=lambda: os.environ.get("P6_USERNAME", ""))
    p6_password: str = field(default_factory=lambda: os.environ.get("P6_PASSWORD", ""))

    outbuild_base_url: str = field(default_factory=lambda: os.environ.get("OUTBUILD_BASE_URL", ""))
    outbuild_api_key: str = field(default_factory=lambda: os.environ.get("OUTBUILD_API_KEY", ""))

    cmic_base_url: str = field(default_factory=lambda: os.environ.get("CMIC_BASE_URL", ""))
    cmic_username: str = field(default_factory=lambda: os.environ.get("CMIC_USERNAME", ""))
    cmic_password: str = field(default_factory=lambda: os.environ.get("CMIC_PASSWORD", ""))

    # ---- Who may see CMiC data (the CMiC Data, My CMiC Jobs and Underbilling pages) ----
    # CMiC's figures arrive company-wide (BigQuery doesn't know who is asking), so AjaxOS decides:
    # people signed in with one of these email domains see everything; nobody else sees any of it.
    # An admin can still set one person to "always" or "never" on the Users page.
    # In demo mode the made-up demo company's domain (DEMO_EMAIL_DOMAIN) is added so the demo works.
    cmic_email_domains: tuple[str, ...] = field(default_factory=lambda: _domains(
        os.environ.get("AJAXOS_CMIC_EMAIL_DOMAINS", "ajaxbuildingcompany.com,ajaxbuilding.com")
        + (f",{DEMO_EMAIL_DOMAIN}" if _flag("AJAXOS_DEMO_MODE", True) else "")))

    # ---- The first administrators (live mode only; see services/accounts.py) ----
    # Email addresses that are always administrators. On start-up (with demo mode off) each one gets an account if it
    # doesn't have one yet. They have no password at first: they set their own with the setup code below.
    admin_emails: tuple[str, ...] = field(default_factory=lambda: _emails(os.environ.get("AJAXOS_ADMIN_EMAILS", "")))
    # A one-time code, kept as a server secret, that lets an admin email above choose its first password. It stops
    # working for that person as soon as they have set one. Blank = only admin-issued codes work.
    setup_code: str = field(default_factory=lambda: os.environ.get("AJAXOS_SETUP_CODE", "").strip())
    # Where the separate demo site lives (its own server and made-up data, e.g. https://ajaxos-demo...). When set, the
    # live site's sign-in page shows a "Demo" button that opens it signed in as the demo administrator. Only https://
    # addresses are used; anything else is ignored. The demo can never see the live site's data: it's another server.
    demo_url: str = field(default_factory=lambda: _https(os.environ.get("AJAXOS_DEMO_URL", "")))

    # ---- Google BigQuery: the CMiC data mart, READ-ONLY (see docs/BIGQUERY.md) ----
    # Which Google Cloud project and dataset hold the CMiC tables. Kept out of the code on purpose
    # (this repository is public); set them on the server.
    bigquery_project: str = field(default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_PROJECT", ""))
    bigquery_dataset: str = field(default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_DATASET", ""))
    bigquery_location: str = field(default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_LOCATION", ""))
    # The service account's key: a file path (Google's standard variable) or the key's JSON text itself
    # (handy for Azure Key Vault references). Only service accounts are accepted - see connectors/bigquery.py.
    bigquery_credentials_file: str = field(default_factory=lambda: os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", ""))
    bigquery_credentials_json: str = field(default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_CREDENTIALS_JSON", ""))
    # Cost guard: BigQuery refuses any single query that would scan more than this many gigabytes.
    bigquery_max_gb: float = field(default_factory=lambda: float(os.environ.get("AJAXOS_BIGQUERY_MAX_GB_PER_QUERY", "2")))
    # The BigQuery table (or view) holding CMiC's month-end UNDERBILLING_CASHPOSITION report, one row per job
    # with the columns BGI reads. Defaults to the export's own name; set it if the mart calls it something else.
    bigquery_underbilling_table: str = field(
        default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_UNDERBILLING_TABLE", "UNDERBILLING_CASHPOSITION_RPT")
    )
    # Which CMiC columns feed which AjaxOS fields (example: docs/bigquery_map.example.json).
    bigquery_map_file: str = field(
        default_factory=lambda: os.environ.get("AJAXOS_BIGQUERY_MAP", (REPO_DIR / "data" / "bigquery_map.json").as_posix())
    )


# One shared, read-only copy of the settings for the whole program.
settings = Settings()
