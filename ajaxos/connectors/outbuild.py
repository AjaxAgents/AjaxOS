"""Outbuild connector (placeholder).

ELI5: Outbuild is a newer, web-based scheduling and look-ahead tool some Ajax
teams use instead of P6. This file holds its place in the system so the
Integrations page, the settings and the tests already know it exists.

Status: NOT IMPLEMENTED. We have not confirmed what API access Outbuild offers
Ajax (endpoint list, auth method, rate limits). Once confirmed, map its
activities and look-ahead tasks into `Activity` / `ActivityLink` the same way
p6.py does, then call `recompute_project()`.
"""
from __future__ import annotations

from sqlmodel import Session

from ..config import settings
from ..models import Project
from .base import Connector, SyncResult


class OutbuildConnector(Connector):
    key = "outbuild"
    label = "Outbuild"
    vendor_docs = "https://www.outbuild.com/"
    feeds = ("schedule", "lookahead")
    env_vars = ("OUTBUILD_BASE_URL", "OUTBUILD_API_KEY")

    def is_configured(self) -> bool:
        return bool(settings.outbuild_base_url and settings.outbuild_api_key)

    def sync_project(self, db: Session, project: Project) -> SyncResult:
        return SyncResult(False, "The Outbuild connector is not built yet: API access still has to be confirmed with Outbuild.")
