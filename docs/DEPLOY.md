# Running AjaxOS without installing anything

Three ways, from "see it now" to "the company website".

## 1. Browser preview (demos, no server at all)

The whole app - the same Python code - runs inside the browser using Pyodide (Python compiled
to WebAssembly). Demo data only; each person's changes are kept in their own browser.

```bash
python scripts/build_preview.py         # -> build/preview/ (~38 MB, carries its own copy of Python)
python scripts/build_preview.py --cdn   # ~1 MB; loads Python from cdn.jsdelivr.net instead
```

Put `build/preview/` on any static host (a claude.ai artifact, SharePoint, Azure Static Web Apps, an S3
bucket) and open `index.html`. The default build downloads nothing from other sites, because many hosts
(claude.ai artifacts included) forbid it. Those hosts often refuse .zip/.whl files too, so the build
stores Python's archives unpacked (text as JSON, compiled parts as .wasm) and `boot.js` zips them back
together in memory. Use `--cdn` only where the page may download from the Pyodide CDN.

How it works: `preview/boot.js` starts Pyodide, loads FastAPI/SQLAlchemy/Pydantic, writes the AjaxOS
code into it and hands every API call to `preview/bridge.py`, which feeds it straight into the FastAPI
app (no network). If a download is refused or missing, the loading screen names the file instead of
waiting. Differences from the server: no threads (FastAPI's
thread pool runs inline), password hashing uses a small pure-Python PBKDF2 (the browser build has
no OpenSSL; demo accounts only), printing and connectors are unavailable.

## 2. A real server, run by IT (recommended for production)

`Dockerfile` builds a container with everything inside. On **Azure App Service (Linux, container)**:

1. Create the App Service (B1 or larger) from the container image, port 8000.
2. App settings: `AJAXOS_SECRET_KEY` (long random string), `AJAXOS_SECURE_COOKIES=1`,
   `AJAXOS_DEMO_MODE=1` until the connectors are live, `AJAXOS_DATABASE_URL` (Azure Database for
   PostgreSQL for production; the default SQLite file needs a mounted `/data` share). For CMiC data, the
   read-only BigQuery settings in docs/BIGQUERY.md.
3. Turn on **App Service Authentication -> Microsoft** so only Ajax / STO Microsoft 365 accounts
   reach the site at all (single sign-on in front of AjaxOS, no code change).
4. Connector credentials go in App settings or Key Vault references - never in the repository.

Any Docker host works the same way: `docker run -p 8000:8000 -e AJAXOS_SECRET_KEY=... ajaxos`.

## 3. GitHub Codespaces (developers)

Open the repository on GitHub -> Code -> Codespaces -> Create, then run `python -m ajaxos --host 0.0.0.0`;
Codespaces forwards the port to a private browser URL.
