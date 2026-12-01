"""CMiC connector: job cost, change orders and month-end billing/cash figures.

ELI5: CMiC is Ajax's accounting system - the official record of what a job is
worth, what it has cost and what has been billed and paid. Executives need those
numbers; the rest of AjaxOS needs them to cross-check the schedule ("we're 60%
built, are we 60% billed?").

Two ways in, because CMiC installs differ:
1. REST API mode  - CMiC's REST services (paths depend on Ajax's CMiC version and
   which APIs are licensed). Needs CMIC_BASE_URL / CMIC_USERNAME / CMIC_PASSWORD.
2. Export mode   - read the same UNDERBILLING_CASHPOSITION_RPT export the BGI
   underbilling report uses today. (BGI needs changes to request the right
   fields from CMiC; when those land, this connector reads the corrected export.)

Status: NOT IMPLEMENTED beyond configuration checks. The finance formulas that
consume this data are complete and tested in services/underbilling.py.
"""
from __future__ import annotations

from sqlmodel import Session

from ..config import settings
from ..models import Project
from .base import Connector, SyncResult


class CMiCConnector(Connector):
    key = "cmic"
    label = "CMiC"
    vendor_docs = "https://cmicglobal.com/"
    feeds = ("budget", "change_orders", "billing", "underbilling", "commitments", "invoicing")
    env_vars = ("CMIC_BASE_URL", "CMIC_USERNAME", "CMIC_PASSWORD")

    def is_configured(self) -> bool:
        return bool(settings.cmic_base_url and settings.cmic_username and settings.cmic_password)

    def sync_project(self, db: Session, project: Project) -> SyncResult:
        return SyncResult(False, "The CMiC connector is not built yet: confirm which CMiC APIs/exports Ajax is licensed for.")
