"""What every connector (Procore, P6, Outbuild, CMiC) must be able to do.

ELI5: A connector is a translator that phones one outside system, asks for a
project's records, and rewrites the answer into AjaxOS's own data model
(models.py). Every translator follows the same rulebook - this file - so the rest
of AjaxOS can say "sync this project" without caring which system is on the line.

Modes a connector can be in:
- "live":  credentials are configured; data comes from the real system.
- "demo":  no credentials, demo mode on; the database holds made-up sample data.
- "off":   no credentials and demo mode off; the tools it feeds show as not connected.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sqlmodel import Session

from ..config import settings
from ..models import Project, SyncRun, utcnow


@dataclass
class SyncResult:
    """What a sync did: did it work, a sentence for people, and how many records of each kind."""

    ok: bool
    message: str
    counts: dict[str, int] = field(default_factory=dict)


class NotConnected(RuntimeError):
    """Raised when someone asks a connector for live data but it has no credentials."""


class Connector(ABC):
    """The shape every outside-system connection follows (Procore, P6, Outbuild, CMiC): say whether it's set up, test the
    connection, and copy one project's data in, recording each run."""
    key: str = ""  # short id: "procore"
    label: str = ""  # display name: "Procore"
    vendor_docs: str = ""  # where a developer reads the vendor's API reference
    feeds: tuple[str, ...] = ()  # tool ids this connector fills (see registry.py)
    env_vars: tuple[str, ...] = ()  # settings needed to go live

    # ---- every connector answers these ----------------------------------------------------

    @abstractmethod
    def is_configured(self) -> bool:
        """True when every credential needed for live mode is present."""

    @property
    def mode(self) -> str:
        """'live' when its credentials are set, otherwise 'demo' (made-up data) or 'off'."""
        if self.is_configured():
            return "live"
        return "demo" if settings.demo_mode else "off"

    def status(self) -> dict:
        """A plain summary for the Integrations page."""
        return {
            "key": self.key,
            "label": self.label,
            "mode": self.mode,
            "configured": self.is_configured(),
            "feeds": list(self.feeds),
            "env_vars": list(self.env_vars),
            "vendor_docs": self.vendor_docs,
        }

    def test_connection(self) -> SyncResult:
        """Make the cheapest possible call to prove the credentials work. Override per vendor."""
        if not self.is_configured():
            return SyncResult(False, f"{self.label} is not configured. Set {', '.join(self.env_vars)}.")
        return SyncResult(False, f"{self.label} connection test is not implemented yet.")

    @abstractmethod
    def sync_project(self, db: Session, project: Project) -> SyncResult:
        """Pull this project's records from the vendor and upsert them into our tables."""

    # ---- shared helper ----------------------------------------------------------------------

    def run_sync(self, db: Session, project: Project) -> SyncRun:
        """Run `sync_project`, record the attempt in SyncRun, and never let one failure crash the app."""
        run = SyncRun(connector=self.key, project_id=project.id)
        db.add(run)
        db.commit()
        try:
            if not self.is_configured():
                raise NotConnected(f"{self.label} is not configured (demo data is in use).")
            result = self.sync_project(db, project)
        except NotConnected as exc:
            result = SyncResult(False, str(exc))
        except Exception as exc:  # a vendor outage must not take AjaxOS down with it
            result = SyncResult(False, f"{self.label} sync failed: {exc}")
        run.ok, run.message, run.counts, run.finished_at = result.ok, result.message, result.counts, utcnow()
        db.add(run)
        db.commit()
        db.refresh(run)
        return run
