"""All connectors, in one dictionary, so the rest of the app can say `CONNECTORS["procore"]`.

ELI5: this is the phone book of outside systems AjaxOS knows how to call.
"""
from __future__ import annotations

from .base import Connector, SyncResult
from .cmic import CMiCConnector
from .outbuild import OutbuildConnector
from .p6 import P6Connector
from .procore import ProcoreConnector

CONNECTORS: dict[str, Connector] = {
    c.key: c for c in (ProcoreConnector(), P6Connector(), OutbuildConnector(), CMiCConnector())
}

__all__ = ["CONNECTORS", "Connector", "SyncResult"]
