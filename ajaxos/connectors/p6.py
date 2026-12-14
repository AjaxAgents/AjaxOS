"""Primavera P6 EPPM connector: activities, relationships and dates.

ELI5: P6 is where the CPM schedule lives. Its web services ("P6 EPPM REST API")
let us sign in once, then ask for a project's activities and the links between
them. We copy those into `Activity` and `ActivityLink`, then run our own CPM
engine (services/cpm.py) over them. Recomputing float ourselves means AjaxOS can
spot a schedule that doesn't add up instead of trusting whatever was exported.

Status: sign-in and the two list calls are written against the documented
`/p6ws/restapi` resources. Field names and the login flow vary between P6
versions and Oracle Primavera Cloud (which uses a different API), so verify
against Ajax's P6 instance before going live.
Docs: https://docs.oracle.com/cd/F25600_01/English/Integration_Documentation/rest_api/
"""
from __future__ import annotations

from datetime import date

import httpx
from sqlmodel import Session, select

from ..config import settings
from ..models import Activity, ActivityLink, Project, utcnow
from ..services.cpm import recompute_project
from .base import Connector, SyncResult

ACTIVITY_FIELDS = ",".join([
    "ObjectId", "Id", "Name", "WBSName", "PlannedDuration", "RemainingDuration", "PercentComplete",
    "Type", "BaselineStartDate", "BaselineFinishDate", "ActualStartDate", "ActualFinishDate",
])
LINK_FIELDS = "PredecessorActivityObjectId,SuccessorActivityObjectId,Type,Lag"


def _d(value) -> date | None:
    """Read a P6 date-time ('2026-12-01T08:00:00') as a plain date."""
    return date.fromisoformat(str(value)[:10]) if value else None


class P6Connector(Connector):
    """The Primavera P6 connection: reads a project's activities and their links from P6's REST API."""
    key = "p6"
    label = "Primavera P6"
    vendor_docs = "https://docs.oracle.com/cd/F25600_01/English/Integration_Documentation/rest_api/"
    feeds = ("schedule", "lookahead", "schedule_health")
    env_vars = ("P6_BASE_URL", "P6_USERNAME", "P6_PASSWORD")

    def is_configured(self) -> bool:
        """Are the P6 address, user name and password set?"""
        return bool(settings.p6_base_url and settings.p6_username and settings.p6_password)

    def _client(self) -> httpx.Client:
        """Sign in; P6 answers with a session cookie that the client keeps for later calls."""
        client = httpx.Client(base_url=settings.p6_base_url.rstrip("/") + "/p6ws/restapi", timeout=60)
        client.post("/login", auth=(settings.p6_username, settings.p6_password)).raise_for_status()
        return client

    def test_connection(self) -> SyncResult:
        """Ask P6 for its project list to prove the connection works."""
        if not self.is_configured():
            return super().test_connection()
        try:
            rows = self._client().get("/project", params={"Fields": "Id,Name"}).json()
            return SyncResult(True, f"Connected. P6 lists {len(rows)} projects.")
        except Exception as exc:
            return SyncResult(False, f"P6 refused the connection: {exc}")

    def sync_project(self, db: Session, project: Project) -> SyncResult:
        """Copy one project's activities and links in from P6, then re-run the critical-path maths so float and the
        finish date are current."""
        if not project.p6_project_id:
            return SyncResult(False, f"{project.number} has no P6 project ObjectId yet.")
        api = self._client()
        flt = f"ProjectObjectId :eq: {project.p6_project_id}"
        acts = api.get("/activity", params={"Fields": ACTIVITY_FIELDS, "Filter": flt}).json()
        by_object_id: dict[str, Activity] = {}
        for i, row in enumerate(acts):
            rec = db.exec(select(Activity).where(Activity.source == "p6", Activity.source_id == str(row["ObjectId"]))).first()
            rec = rec or Activity(project_id=project.id, code="", name="", source="p6", source_id=str(row["ObjectId"]))
            rec.code, rec.name, rec.wbs = row.get("Id", ""), row.get("Name", ""), row.get("WBSName", "")
            # P6 durations are in hours; 8 hours = 1 working day.
            rec.duration_days = round(float(row.get("PlannedDuration") or 0) / 8)
            rec.remaining_days = round(float(row.get("RemainingDuration") or 0) / 8)
            pct = float(row.get("PercentComplete") or 0)
            rec.pct_complete = pct * 100 if pct <= 1 else pct  # P6 may send 0.45 or 45 for 45%
            rec.is_milestone = "Milestone" in str(row.get("Type", ""))
            rec.baseline_start, rec.baseline_finish = _d(row.get("BaselineStartDate")), _d(row.get("BaselineFinishDate"))
            rec.actual_start, rec.actual_finish = _d(row.get("ActualStartDate")), _d(row.get("ActualFinishDate"))
            rec.sort_order, rec.synced_at = i, utcnow()
            db.add(rec)
            by_object_id[str(row["ObjectId"])] = rec
        db.flush()

        # Replace the links wholesale: relationships have no stable ID worth matching on.
        for old in db.exec(select(ActivityLink).where(ActivityLink.project_id == project.id)).all():
            db.delete(old)
        links = api.get("/relationship", params={"Fields": LINK_FIELDS, "Filter": flt}).json()
        for row in links:
            pred = by_object_id.get(str(row.get("PredecessorActivityObjectId")))
            succ = by_object_id.get(str(row.get("SuccessorActivityObjectId")))
            if pred and succ:
                kind = {"Finish to Start": "FS", "Start to Start": "SS", "Finish to Finish": "FF", "Start to Finish": "SF"}
                db.add(ActivityLink(project_id=project.id, predecessor_id=pred.id, successor_id=succ.id,
                                    kind=kind.get(row.get("Type", ""), "FS"), lag_days=round(float(row.get("Lag") or 0) / 8)))
        db.commit()
        recompute_project(db, project)
        return SyncResult(True, f"Pulled {len(acts)} activities and {len(links)} relationships from P6.",
                          {"activities": len(acts), "relationships": len(links)})
