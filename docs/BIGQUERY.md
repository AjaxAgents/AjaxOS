# CMiC data from Google BigQuery (read-only)

AjaxOS reads Ajax's CMiC data mart in BigQuery to fill the Budget, Change Orders, Billing &
Cash, Underbilling and Status Report tools. It **only reads**. This page is for IT: how to set
up the connection, and why AjaxOS can't change any data even if something goes wrong.

## Why it is read-only: four locks

| Check | Lock | What would have to go wrong to break it |
|---|---|---|
| BQ-1 | AjaxOS signs in with Google's **read-only BigQuery scope** (`bigquery.readonly`, shown by Google as "View your data in Google BigQuery"). Google itself refuses any change made with that sign-in. | Someone edits `connectors/bigquery.py`, and the BQ-1 test and check both stop it. |
| BQ-2 | Only a **service account** (or Workload Identity Federation) is accepted. A person's own sign-in is refused, because Google ignores a requested scope for personal sign-ins. | Nothing: AjaxOS refuses to start the connection. |
| BQ-3 / BQ-4 | Before reading anything, AjaxOS asks Google (`tables.testIamPermissions`) what the account may do on every table it will read. If it could **update, delete, or change permissions on any of them, AjaxOS refuses to read at all**. A leaked key file therefore can't be used to change CMiC data either. | IT gives the account an editor role. AjaxOS then stops and says so on the Integrations page. |
| BQ-5 + guard | AjaxOS never runs SQL that a person typed. It builds each `SELECT` itself from checked names, passes values as parameters, and a final guard rejects anything that isn't a single `SELECT`. Every query is capped (default 2 GB scanned, `AJAXOS_BIGQUERY_MAX_GB_PER_QUERY`). | Covered by tests (`tests/test_bigquery.py`), which also fail the build if the code ever calls any BigQuery method other than the five read methods. |

AjaxOS re-runs BQ-1 to BQ-5 at least every six hours and before reading a table it hasn't checked.
Previewing rows writes an entry to the AjaxOS audit trail.

Notes:
- BQ-4 checks rights on the tables AjaxOS reads. A right to *create new tables* in the dataset can't
  be tested that way, but it is still blocked by the read-only scope (BQ-1) and by giving the
  account only the two roles below.
- Reading a table page by page (the "Preview" button) costs nothing in BigQuery. Sync queries are
  billed by bytes scanned, so the 2 GB cap limits the cost of any single query.

## Setup (IT, about 15 minutes)

1. **Create a service account** in the Google Cloud project that holds the CMiC mart, e.g.
   `ajaxos-reader` ("AjaxOS - read only").
2. **Give it exactly two roles, nothing else:**
   - **BigQuery Data Viewer** (`roles/bigquery.dataViewer`) on the **CMiC dataset only**.
     Console: BigQuery > the dataset > Share > Manage permissions > Add principal. Or, run as an admin:
     ```sql
     GRANT `roles/bigquery.dataViewer` ON SCHEMA `PROJECT_ID`.DATASET
     TO "serviceAccount:ajaxos-reader@PROJECT_ID.iam.gserviceaccount.com"
     ```
   - **BigQuery Job User** (`roles/bigquery.jobUser`) on the project. This lets it run `SELECT`
     queries and gives no access to data on its own.

   Do **not** use BigQuery User, Data Editor, Data Owner, Admin, Editor or Owner. AjaxOS refuses to
   read if the account can change the tables (BQ-4).
3. **Give AjaxOS the identity.** Either of these works:
   - Preferred: **Workload Identity Federation** from the Azure App Service's managed identity,
     so no key file exists at all. Point `GOOGLE_APPLICATION_CREDENTIALS` at the
     `external_account` configuration file.
   - Or a **JSON key**. Store it in Azure Key Vault and reference it from the App Service setting
     `AJAXOS_BIGQUERY_CREDENTIALS_JSON`. Never email it, put it in the code folder, or commit it.
4. **Set these App Service settings:**
   ```
   AJAXOS_BIGQUERY_PROJECT=<project id>
   AJAXOS_BIGQUERY_DATASET=<the CMiC dataset>
   AJAXOS_BIGQUERY_CREDENTIALS_JSON=@Microsoft.KeyVault(...)   # or GOOGLE_APPLICATION_CREDENTIALS
   AJAXOS_BIGQUERY_MAX_GB_PER_QUERY=2
   ```
5. In AjaxOS go to **Admin > Integrations > CMiC (BigQuery) > Run read-only checks**. All five checks
   must show green before AjaxOS reads anything.

## The month-end underbilling report

The Underbilling page reads CMiC's UNDERBILLING_CASHPOSITION report: one row per job, with the
columns BGI already reads from the Excel export (`JOB_CODE`, `COST_TO_DATE`, `BILLED_TO_DATE`, ...,
and `SUBJOB_DETAIL` with each sub-job's figures). That export's sub-job column is in BigQuery's own
format, so the report comes from a BigQuery table. AjaxOS reads it by those same column names, with
no field map needed. Set `AJAXOS_BIGQUERY_UNDERBILLING_TABLE` if the table isn't called
`UNDERBILLING_CASHPOSITION_RPT`. **From BigQuery** on the Underbilling page loads the current month
through the same read-only checks. Until then, finance can load the same report as an .xlsx or .csv.
Each month is kept, so last month's figures come from last month's load.

## The field map

CMiC column names differ between installs, so a small JSON file says which column fills which
AjaxOS field: `data/bigquery_map.json` on the server (or wherever `AJAXOS_BIGQUERY_MAP` points).
`docs/bigquery_map.example.json` shows the shape. Every name in it is a placeholder.

To get the real names without sharing any data, run `scripts/bigquery_schema.py` in Google Cloud
Shell. It lists tables and columns (names, types, row counts) and reads no rows:

```bash
git clone https://github.com/AjaxAgents/AjaxOS && cd AjaxOS
pip install --user google-cloud-bigquery
python3 scripts/bigquery_schema.py --project PROJECT_ID --dataset DATASET
```

The Integrations page also lists every table and column once the connection passes its checks.
It shows which AjaxOS field each column feeds and flags any mapped column that doesn't exist.

Each project links to CMiC through its **CMiC job code** (`Project.cmic_job_code`). A sync reads every
mapped table for that job first and saves nothing until all the reads succeed. It then replaces that
project's CMiC budget, change order and billing rows. The project, dataset and job codes are server
settings and data, never part of this public repository.
