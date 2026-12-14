<!-- summary: how AjaxOS reads the CMiC data mart without ever being able to change it -->
## BigQuery: read-only, four locks deep

Ajax's CMiC data sits in Google BigQuery. AjaxOS must be able to **read** it and must never be able to **change** it. So
there isn't one lock but four, and AjaxOS refuses to read anything until it has checked every one. The plain-English
version for IT is [docs/BIGQUERY.md](@docs/BIGQUERY.md); the code is [connectors/bigquery.py](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery).

### The locks

1. **The sign-in itself is read-only (BQ-1).** AjaxOS asks Google only for the
   [read-only scope](@ajaxos/connectors/bigquery.py:READ_ONLY_SCOPE), "view your BigQuery data".
   [load_read_only_credentials](@ajaxos/connectors/bigquery.py:load_read_only_credentials) loads the credentials with only
   that scope, and [_real_client](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery._real_client) refuses to continue if the
   library ever tries to widen it.
2. **Only a service account (BQ-2).** A robot account, never a person's own sign-in, because a person's account usually
   can change things. [is_service_identity](@ajaxos/connectors/bigquery.py:is_service_identity) checks.
3. **The account can't change the tables (BQ-3, BQ-4).** AjaxOS asks Google which permissions the account has on each table
   it reads. It must be able to read ([READ_PERMISSIONS](@ajaxos/connectors/bigquery.py:READ_PERMISSIONS)) and must have none
   of the [write permissions](@ajaxos/connectors/bigquery.py:WRITE_PERMISSIONS). If it could change anything, AjaxOS refuses
   to use it at all, even though it would never try. [check](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.check) runs these.
4. **Only one SELECT, capped (BQ-5).** Queries are built by AjaxOS itself with [build_select](@ajaxos/connectors/bigquery.py:build_select):
   names are checked by [ident](@ajaxos/connectors/bigquery.py:ident), values are passed as parameters (never pasted into the
   text), and [assert_select_only](@ajaxos/connectors/bigquery.py:assert_select_only) refuses anything that isn't a single
   SELECT. Every query has a size cap so a mistake can't run up a bill. **Nobody can type their own SQL** into AjaxOS.

Before every read, [_require_safe](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery._require_safe) makes sure the checks
passed recently (they're redone at least every six hours) and covered the table being read.

### Only five doors

The class has exactly five methods that talk to BigQuery: [tables](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.tables),
[schema](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.schema), [preview](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.preview),
[select](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.select) and the safety [check](@ajaxos/connectors/bigquery.py:ReadOnlyBigQuery.check).
A test reads the code itself and fails if anything else ever touches the BigQuery client.

### For admins

The [BigQuery panel](@ajaxos/static/js/views/admin.js:bigQueryPanel) on the Integrations page shows the settings and each
lock's result ([status](@ajaxos/api/bigquery.py:status)). Admins can [browse table names](@ajaxos/static/js/views/admin.js:browseTables)
and [columns](@ajaxos/static/js/views/admin.js:openTable) (names only) and preview 20 rows, which is audited
([table_preview](@ajaxos/api/bigquery.py:table_preview)). To set up the field map without seeing any data,
[bigquery_schema.py](@scripts/bigquery_schema.py:main) lists table and column names only. Project and dataset names stay out of
the repository.
