"""List the tables and columns of a BigQuery dataset - names and types only, never any data.

ELI5: before AjaxOS can read the CMiC data mart it needs to know what the tables and columns
are called. This script asks BigQuery for that "table of contents" and saves it to a JSON
file you can send to whoever writes the AjaxOS field map. It reads NO rows: it only calls
"list tables" and "describe table", which cannot change anything. Row counts and sizes come
from the table descriptions, not from reading the data.

Easiest place to run it: Google Cloud Shell (the >_ button at the top of console.cloud.google.com),
which already has Python and your Google sign-in. No install on your laptop.

    pip install --user google-cloud-bigquery        # once, if Cloud Shell doesn't have it
    python3 bigquery_schema.py --project YOUR-PROJECT --dataset YOUR_DATASET
    # -> bigquery_schema.json  (Cloud Shell: More (three dots) > Download file)

The output lists table and column names, types, descriptions, row counts and sizes. It is
not committed to the (public) AjaxOS repository.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

READ_ONLY_SCOPE = "https://www.googleapis.com/auth/bigquery.readonly"


def main() -> int:
    """List the dataset's tables and columns (names and types only, never data) into a JSON file, using the same read-
    only client as the server."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", required=True, help="Google Cloud project that holds the dataset")
    ap.add_argument("--dataset", required=True, help="the dataset (e.g. the CMiC data mart)")
    ap.add_argument("--out", default="bigquery_schema.json")
    a = ap.parse_args()
    try:
        import google.auth
        from google.cloud import bigquery
    except ImportError:
        print("Install the BigQuery library first:  pip install --user google-cloud-bigquery", file=sys.stderr)
        return 1

    # Ask for the read-only scope. (Google applies it to service accounts; a personal sign-in keeps
    # its own scopes, which is why this script only ever calls the two "describe" methods below.)
    creds, _ = google.auth.default(scopes=[READ_ONLY_SCOPE])
    client = bigquery.Client(project=a.project, credentials=creds)

    tables = []
    for item in client.list_tables(f"{a.project}.{a.dataset}"):  # metadata only
        t = client.get_table(item.reference)  # metadata only: schema, row count, size
        tables.append({
            "table": t.table_id,
            "type": t.table_type,
            "rows": t.num_rows,
            "bytes": t.num_bytes,
            "modified": t.modified.isoformat() if t.modified else None,
            "description": t.description or "",
            "columns": [{"name": f.name, "type": f.field_type, "mode": f.mode, "description": f.description or ""} for f in t.schema],
        })
        print(f"  {t.table_id:<40} {t.num_rows or 0:>12,} rows  {len(t.schema):>4} columns")

    out = {"project": a.project, "dataset": a.dataset, "generated_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
           "note": "Names and types only - no data rows.", "tables": tables}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(f"\nSaved {len(tables)} tables to {a.out}. It holds names and types only, no data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
