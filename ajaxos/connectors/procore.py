"""Procore connector: submittals, RFIs, daily logs and the directory.

ELI5: Procore lets approved programs read a company's projects through its REST
API. We sign in as a "Developer Managed Service Account" (a robot user the Procore
company admin creates and grants tools to), get a short-lived access token, and
then ask for records page by page. Each record is translated into our own model
(e.g. a Procore submittal becomes an AjaxOS `Submittal`) and saved, matched on
`source_id` so re-running a sync updates rows instead of duplicating them.

Status: the HTTP plumbing (token, paging, company header) is complete. The field
mappings below follow Procore's published REST v1.0 resources but MUST be checked
against a sandbox company before going live - Procore adds fields over time and
some are configurable per company.
Docs: https://developers.procore.com/reference/rest
"""
from __future__ import annotations

import time
from datetime import date
from typing import Any, Iterator

import httpx
from sqlmodel import Session, select

from ..config import settings
from ..models import RFI, Project, Submittal, utcnow
from .base import Connector, SyncResult

# Procore's sign-in server. Sandbox companies use https://login-sandbox.procore.com.
LOGIN_URL = "https://login.procore.com/oauth/token"
PAGE_SIZE = 100


def _d(value: Any) -> date | None:
    """Procore sends dates as 'YYYY-MM-DD' or full timestamps; keep just the day."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


class ProcoreClient:
    """A tiny Procore REST client: gets a token, adds the right headers, follows pages."""

    def __init__(self, client_id: str, client_secret: str, company_id: str, base_url: str):
        """Remember the Procore app's id, secret, company and address. The access token is fetched when first needed."""
        self.client_id, self.client_secret = client_id, client_secret
        self.company_id, self.base_url = company_id, base_url.rstrip("/")
        self._token: str | None = None
        self._token_expires = 0.0
        self._http = httpx.Client(timeout=30)

    def _auth_header(self) -> dict[str, str]:
        """Fetch (or reuse) an access token using the client-credentials grant."""
        if not self._token or time.time() > self._token_expires - 60:
            resp = self._http.post(
                LOGIN_URL,
                data={"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.client_secret},
            )
            resp.raise_for_status()
            body = resp.json()
            self._token = body["access_token"]
            self._token_expires = time.time() + int(body.get("expires_in", 3600))
        return {"Authorization": f"Bearer {self._token}", "Procore-Company-Id": str(self.company_id)}

    def get(self, path: str, **params: Any) -> Any:
        """One GET request to Procore's API with a valid access token; stops with an error if Procore says no."""
        resp = self._http.get(f"{self.base_url}{path}", headers=self._auth_header(), params=params)
        resp.raise_for_status()
        return resp.json()

    def paged(self, path: str, **params: Any) -> Iterator[dict]:
        """Yield every record from a list endpoint, one page at a time."""
        page = 1
        while True:
            batch = self.get(path, page=page, per_page=PAGE_SIZE, **params)
            if not batch:
                return
            yield from batch
            if len(batch) < PAGE_SIZE:
                return
            page += 1


class ProcoreConnector(Connector):
    """The Procore connection: submittals, RFIs, daily logs, directory, documents, drawings and photos."""
    key = "procore"
    label = "Procore"
    vendor_docs = "https://developers.procore.com/reference/rest"
    feeds = ("submittals", "rfis", "daily_log", "directory", "company_directory", "documents", "drawings", "photos")
    env_vars = ("PROCORE_CLIENT_ID", "PROCORE_CLIENT_SECRET", "PROCORE_COMPANY_ID")

    def is_configured(self) -> bool:
        """Are the Procore app id, secret and company id set?"""
        return bool(settings.procore_client_id and settings.procore_client_secret and settings.procore_company_id)

    def client(self) -> ProcoreClient:
        """A Procore API client using the server's settings."""
        return ProcoreClient(settings.procore_client_id, settings.procore_client_secret,
                             settings.procore_company_id, settings.procore_base_url)

    def test_connection(self) -> SyncResult:
        """Ask Procore for the company's project list to prove the connection works."""
        if not self.is_configured():
            return super().test_connection()
        try:
            projects = self.client().get("/rest/v1.0/projects", company_id=settings.procore_company_id)
            return SyncResult(True, f"Connected. Procore lists {len(projects)} projects for this company.")
        except Exception as exc:
            return SyncResult(False, f"Procore refused the connection: {exc}")

    def sync_project(self, db: Session, project: Project) -> SyncResult:
        """Copy one project's submittals and RFIs in from Procore, updating ones already copied (matched by Procore's own
        id)."""
        if not project.procore_project_id:
            return SyncResult(False, f"{project.number} has no Procore project ID yet. Add it on the project's settings.")
        api, pid = self.client(), project.procore_project_id
        counts = {"submittals": 0, "rfis": 0}

        # --- Submittals -> Submittal ---------------------------------------------------------
        for row in api.paged(f"/rest/v1.0/projects/{pid}/submittals"):
            rec = db.exec(select(Submittal).where(Submittal.source == "procore", Submittal.source_id == str(row["id"]))).first()
            rec = rec or Submittal(project_id=project.id, number="", title="", source="procore", source_id=str(row["id"]))
            spec = row.get("specification_section") or {}
            rec.number = str(row.get("formatted_number") or row.get("number") or "")
            rec.revision = int(row.get("revision") or 0)
            rec.title = row.get("title") or ""
            rec.spec_section = " - ".join(x for x in (spec.get("number"), spec.get("description")) if x)
            rec.kind = (row.get("type") or {}).get("name") or rec.kind
            rec.status = (row.get("status") or {}).get("name") or rec.status
            rec.ball_in_court = ", ".join(b.get("name", "") for b in row.get("ball_in_court") or [])
            rec.responsible_company = (row.get("responsible_contractor") or {}).get("name", "")
            rec.due_from_design = _d(row.get("due_date"))
            rec.required_on_site = _d(row.get("required_on_site_date"))
            rec.lead_time_days = int(row.get("lead_time") or 0)
            rec.synced_at = utcnow()
            db.add(rec)
            counts["submittals"] += 1

        # --- RFIs -> RFI -------------------------------------------------------------------
        for row in api.paged(f"/rest/v1.0/projects/{pid}/rfis"):
            rec = db.exec(select(RFI).where(RFI.source == "procore", RFI.source_id == str(row["id"]))).first()
            rec = rec or RFI(project_id=project.id, number=0, subject="", source="procore", source_id=str(row["id"]))
            rec.number = int(row.get("number") or 0)
            rec.subject = row.get("subject") or ""
            rec.status = (row.get("status") or "open").title()
            rec.ball_in_court = (row.get("ball_in_court") or {}).get("name", "")
            rec.assignee = ", ".join(a.get("name", "") for a in row.get("assignees") or [])
            rec.created = _d(row.get("created_at"))
            rec.due = _d(row.get("due_date"))
            rec.cost_impact = ((row.get("cost_impact") or {}).get("status") or "TBD").title()
            rec.schedule_impact = ((row.get("schedule_impact") or {}).get("status") or "TBD").title()
            rec.synced_at = utcnow()
            db.add(rec)
            counts["rfis"] += 1

        db.commit()
        return SyncResult(True, f"Pulled {counts['submittals']} submittals and {counts['rfis']} RFIs from Procore.", counts)
