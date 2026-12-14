<!-- summary: how AjaxOS pulls data in from Procore, P6, Outbuild and CMiC, and the Integrations page -->
<!-- tools: integrations -->
## Talking to other systems

A **connector** is how AjaxOS copies data in from another company's system. Every connector follows the same shape,
[Connector](@ajaxos/connectors/base.py:Connector), so the rest of AjaxOS never cares which vendor it's talking to. All of
them are listed in one dictionary, [CONNECTORS](@ajaxos/connectors/__init__.py:CONNECTORS).

### What every connector does

- **Say whether it's set up** ([is_configured](@ajaxos/connectors/base.py:Connector.is_configured)): are its credentials
  present? Its [mode](@ajaxos/connectors/base.py:Connector.mode) is then "live", or "demo" (made-up data) or "off".
- **Test the connection** ([test_connection](@ajaxos/connectors/base.py:Connector.test_connection)): the cheapest possible
  call to prove the credentials work, without copying anything.
- **Sync a project** ([sync_project](@ajaxos/connectors/base.py:Connector.sync_project)): copy one project's records in.
  Records are matched by `(source, source_id)`, so syncing twice updates instead of duplicating.
- [run_sync](@ajaxos/connectors/base.py:Connector.run_sync) wraps every sync: it records the attempt as a
  [SyncRun](@ajaxos/models.py:SyncRun) and makes sure one failure can never crash the app.

Credentials come only from [the settings](@ajaxos/config.py:Settings), never from the code.

### The connectors

- **Procore** ([ProcoreConnector](@ajaxos/connectors/procore.py:ProcoreConnector)): today it copies submittals and RFIs;
  daily logs and the directory are next. [ProcoreClient](@ajaxos/connectors/procore.py:ProcoreClient) signs in with the app's id and secret, keeps the
  access token fresh, and [pages](@ajaxos/connectors/procore.py:ProcoreClient.paged) through long lists.
- **Primavera P6** ([P6Connector](@ajaxos/connectors/p6.py:P6Connector)): activities and links from P6's REST API. After a
  sync it re-runs [the critical-path maths](@ajaxos/services/cpm.py:recompute_project) so float and dates are current.
- **Outbuild** ([OutbuildConnector](@ajaxos/connectors/outbuild.py:OutbuildConnector)): waiting on API access from Outbuild,
  so it honestly says "not built yet" instead of pretending.
- **CMiC** ([CMiCConnector](@ajaxos/connectors/cmic.py:CMiCConnector)): CMiC's data lives in a Google BigQuery data mart, so
  this reads it through [the read-only BigQuery client](#bigquery-read-only-four-locks-deep). The **CMiC field map**
  ([cmic_mapping.py](@ajaxos/connectors/cmic_mapping.py:parse)) says which BigQuery table and column fills each AjaxOS field,
  so nobody hard-codes table names. [read_underbilling_report](@ajaxos/connectors/cmic.py:CMiCConnector.read_underbilling_report)
  reads the month-end underbilling export.

To wire a new connector: implement `sync_project()` in `connectors/<vendor>.py`, match records by `(source, source_id)`,
and call `recompute_project()` after schedule syncs.

### The Integrations page

[renderIntegrations](@ajaxos/static/js/views/admin.js:renderIntegrations) is the fuse box (admins only). Each card says
whether that system is connected, which AjaxOS tools it feeds, which settings it still needs, and its recent sync runs
([integrations](@ajaxos/api/admin.py:integrations)). **Test** calls [test_integration](@ajaxos/api/admin.py:test_integration);
**Sync now** calls [sync_integration](@ajaxos/api/admin.py:sync_integration), which is audited. The BigQuery panel is
explained in the next chapter.
