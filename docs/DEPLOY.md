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

## 2b. Azure Container Apps, deployed by GitHub (small demo site)

What runs the demo today. Every change merged to `main` is tested, packed into a container image on
GitHub's registry (`ghcr.io/ajaxagents/ajaxos`, public like the repo) and put live by
`.github/workflows/azure.yml`. Scales to zero when idle, so a demo costs close to nothing; the first visit
after a quiet spell takes ~20-40 seconds to wake. The SQLite database sits on an Azure Files share mounted at
`/data` (journal mode DELETE, `nobrl` mount option), so it survives restarts and new versions. At most one
copy runs, because SQLite wants a single writer.

One-time setup (Azure owner, ~2 minutes):

1. In the Azure portal open Cloud Shell (Bash) and run
   `curl -fsSLO https://raw.githubusercontent.com/AjaxAgents/AjaxOS/main/deploy/azure/setup-access.sh && bash setup-access.sh`.
   It switches on Container Apps, creates the `AjaxOS` resource group (East US 2) and a managed identity that
   GitHub may sign in as **only from main of AjaxAgents/AjaxOS** (OIDC, no password; both of GitHub's subject
   formats, owner/repo and owner@id/repo@id), with Contributor on that
   resource group only. It prints three IDs.
2. In GitHub: Settings -> Secrets and variables -> Actions: secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
   `AZURE_SUBSCRIPTION_ID` (the printed IDs) and the variable `AZURE_DEPLOY` = `on`.
3. Run the "Deploy to Azure" workflow (or merge anything). The first run creates the storage account, the
   Container Apps environment and the app (`deploy/azure/provision.sh`, `deploy/azure/containerapp.yaml`) and
   prints the site's address in the run summary.

The sign-in cookie key is generated inside the first deployment and kept only as an Azure secret. A new site
starts in demo mode with the demo accounts on the sign-in page. This is for fictional demo data: real
CMiC/BigQuery credentials belong in the company's Azure (section 2).

**Going live (no demo data).** In Cloud Shell:
`curl -fsSLO https://raw.githubusercontent.com/AjaxAgents/AjaxOS/main/deploy/azure/go-live.sh && bash go-live.sh you@ajaxbuilding.com`.
It turns demo mode off, points the app at a fresh database file (`/data/ajaxos-live.db`; the demo file stays
untouched), makes the given emails administrators, and stores a one-time setup code as the Azure secret
`setup-code` without printing it. Read the code yourself with
`az containerapp secret show -n ajaxos -g AjaxOS --secret-name setup-code --query value -o tsv`, then on the sign-in
page choose "First time here? Use a setup code". After that, add people on Users & Permissions: each gets their own
one-time code (7 days). Tools whose system isn't connected show "to be implemented" until it is.

**Demo site next to the live one.** Every deploy also updates a second app, `ajaxos-demo`, created the first time
from the same recipe: demo mode, made-up data, its own database file (`/data/ajaxos.db`). Point the live site at it
once and its sign-in page gets a **Demo** button that opens the demo signed in as the demo administrator:
`az containerapp update -n ajaxos -g AjaxOS --set-env-vars AJAXOS_DEMO_URL=https://$(az containerapp show -n ajaxos-demo -g AjaxOS --query properties.configuration.ingress.fqdn -o tsv)`.
The spend cap switches both apps off and on together.

**Spend cap.** Azure budgets only send emails, so
`curl -fsSLO https://raw.githubusercontent.com/AjaxAgents/AjaxOS/main/deploy/azure/spend-cap.sh && bash spend-cap.sh --test`
adds a monthly budget on the `AjaxOS` resource group ($15 by default; `LIMIT=` to change) that emails at 50% and on
a forecast overrun, and at 80% calls a Logic App that **stops** the container app (a stopped app costs nothing).
Another Logic App starts it again on the 1st (00:10 UTC, with retries at 06:10, 12:10 and 18:10). Both may only start/stop that one app (custom role
"AjaxOS site switch"). Azure's cost data lags 8-24 hours, hence 80% rather than 100%. `--test` flips the switch
once to prove it. While the app is stopped, deploys skip it instead of starting it (provision.sh).

Rough cost at 0.5 vCPU / 1 GiB, East US, pay-as-you-go: the monthly free grant (180,000 vCPU-seconds, 360,000
GiB-seconds, 2 million requests) covers about 100 hours awake; after that about $0.054 per awake hour, so roughly
$34 if it never slept. It sleeps after a few idle minutes. Storage for the database is a few cents.

## 3. GitHub Codespaces (developers)

Open the repository on GitHub -> Code -> Codespaces -> Create, then run `python -m ajaxos --host 0.0.0.0`;
Codespaces forwards the port to a private browser URL.
