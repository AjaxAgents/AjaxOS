# AjaxOS

**One website for every Ajax Building Company project.** Schedule (Primavera P6 / Outbuild), submittals and RFIs (Procore), daily logs, deliveries, AHJ inspections and job cost (CMiC) in one place - cross-checked against each other, fast, and arranged the way each person wants.

> The goal: nobody should need to open P6, Procore or CMiC to do their job or to get an accurate, validated report.

![status](https://img.shields.io/badge/status-backbone%20%2F%20demo%20data-blue)

---

## Try it in two minutes

**Can't install Python (corporate laptop)?** Use the browser preview: the whole app runs inside a web
page, nothing to install - see [docs/DEPLOY.md](docs/DEPLOY.md). For the permanent company website, IT can
run the included `Dockerfile` (Azure App Service with Microsoft sign-in is the recommended setup).

To run it on your own computer you need **Python 3.11 or newer** ([python.org](https://www.python.org/downloads/) - tick "Add python.exe to PATH" on Windows).

**Windows:** double-click `start.bat`.
**Mac / Linux:** `./start.sh`

The first run installs what it needs, fills a local database with **made-up demo projects**, and opens http://127.0.0.1:8800. (On Windows the Python environment and database live in `%LOCALAPPDATA%\AjaxOS`, so a copy of this folder on a OneDrive-synced desktop is fine. Delete `%LOCALAPPDATA%\AjaxOS\ajaxos.db` to reset the demo.) Pick a demo account on the sign-in page to see AjaxOS as that role (password for all: `AjaxOS2026!`):

| Role | Demo person | Lands on |
|---|---|---|
| Administrator | Alex Morgan | Everything, including Integrations and Users |
| Executive | Evelyn Carter | Portfolio, money, status reports, underbilling |
| Project Manager | Priya Shah | Submittals, RFIs, change orders |
| Superintendent | Marcus Bell | Daily log, deliveries, inspections, look-ahead |
| Scheduler | Dana Ruiz | Schedule, look-ahead |
| Viewer | Sam Whitfield | Read-only, no job cost |

Every company, person and number in demo mode is fictional.

## What works today

| Area | What you can do | Source system |
|---|---|---|
| **Portfolio** | Health of every job: % complete vs plan, forecast finish vs contract, forecast vs budget, open RFIs, submittals at risk. Cards or sortable table. | all |
| **Project Home** | Customizable dashboard - drag widgets, resize, add/remove, saved per person, sensible default per role. | all |
| **Schedule** | Fast Gantt: WBS groups, critical path, baseline bars, logic lines, week/month/quarter zoom, filters. Record progress and the **CPM engine re-runs instantly** (forward/backward pass, total float, negative float against the contract date). | P6 |
| **Look-Ahead** | 3- or 6-week day-by-day sheet grouped by company or area; update % complete inline. | P6 |
| **Submittals** | Register with tabs, filters, grouping, column chooser. Each submittal is tied to the activity it feeds, so AjaxOS flags **"approval + lead time lands after the install date"**. Procurement timeline per item. | Procore + P6 |
| **RFIs** | Register, create, answer & close, cost/schedule impact, critical-path warning. | Procore |
| **Submittal & RFI Health** | Risk queue of open submittals and RFIs against the work they feed: latest safe submission date, review overdue, need-by passed (rules SRH-1..6), a 0-100 health index, saved weekly/monthly reviews with a trend, exceptions export, and CSV import to test a job's own logs. | Procore + P6 |
| **Daily Log** | Weather, manpower, notes; work in progress, deliveries and inspections **fill themselves in** from the other tools; copy yesterday's crews. | Procore |
| **Deliveries** | Gate board by hour; booking runs the **Granted delivery rules live as you type** (notice, gate hours, slot capacity, look-ahead, early arrival, size, duplicates). | AjaxOS (Granted rules) |
| **Inspections** | Requests and results per project, pass rate, one-click links to each jurisdiction's portal; AHJ directory. | AjaxOS |
| **Budget / Change Orders / Billing** | Job cost by cost code, change orders, month-end billing with the **BGI underbilling formulas worked out** for every figure. | CMiC |
| **Underbilling** | Company month-end Adjusted Underbillings schedule from CMiC's UNDERBILLING_CASHPOSITION export, the **whole BGI rulebook** (E1-E7 re-checked against the file, P1-P2, S1-S6, X0-X1, AP by category). Load the month's .xlsx/.csv or read it from BigQuery; each month is kept, so last month's change needs no hand-made file. Job drill-down with every formula, Excel download, and an issued-schedule check. | CMiC |
| **CMiC Data** | Every CMiC job's month-end figures in one table with a dropdown for every way to slice them (month-end, business unit, PX, region, area manager, status, billing position, underbilled band, contract size, AR status, failed checks, followed jobs, linked to AjaxOS), group-by, column sets, live totals and CSV export. **Company emails only** (`AJAXOS_CMIC_EMAIL_DOMAINS`, admins can override per person). | CMiC |
| **My CMiC Jobs** | Just the jobs you pick (saved for you), with change since last month and trend; build reports on any jobs, add/remove jobs per report, and the next report starts from your last one. Print or Excel. Company emails only. | CMiC |
| **CheatSheet** | Every part of AjaxOS explained like you're five, with the code beside the explanation: click a word and the exact lines open on the right. Also on GitHub as [CheatSheet.md](CheatSheet.md). The book button on every page opens that page's chapter. | - |
| **Status Report** | One report from every system with **cross-system validation checks**; save frozen snapshots; print / PDF. | all |
| **Monthly Scorecard** | The monthly IOR deliverables per project: tick, due dates, notes, history by month and a regional view of every project. Shows where AjaxOS already holds the proof (a saved health review or status report). Also on Project Home. | AjaxOS |
| **Search** | `Ctrl K` (or `/`) jumps to any project, tool, submittal, RFI, activity or company. | all |
| **Admin** | Integrations status (test / sync), users, roles and CMiC access, permission grid, audit trail of every change. The CMiC data mart panel runs the **read-only checks (BQ-1..5)** and browses BigQuery tables. | - |

Anything not built yet is in the menus with hazard tape: click it and you get the **Under Construction** popup.

## How it fits together

```
 Procore ─┐                                        ┌─ Portfolio / Project Home
 P6 ──────┤   connectors/  ->  one data model  ->  ├─ Schedule, Look-Ahead
 Outbuild ┤   (translate)      (models.py,         ├─ Submittals, RFIs, Daily Log
 CMiC ────┘                     SQL database)      ├─ Deliveries, Inspections
                                     │             ├─ Budget, Billing, Underbilling
                    services/ (CPM, BGI rules,     └─ Status Report (cross-checked)
                    Granted rules, report checks)
```

Python ([FastAPI](https://fastapi.tiangolo.com/) + [SQLModel](https://sqlmodel.tiangolo.com/)) on the server; plain JavaScript modules in the browser - **no Node, no build step**: edit a file, refresh the page. Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Look and feel: [docs/DESIGN.md](docs/DESIGN.md). What's next: [docs/ROADMAP.md](docs/ROADMAP.md).

```
ajaxos/
  main.py            the web server (routes, security headers, static files)
  config.py          every setting, read from environment variables / .env
  models.py          the data model: one shape for every record from every system
  registry.py        every tool: name, menu group, live / under construction, who may use it
  security.py        sign-in, sessions, permission guards
  api/               the JSON API the website calls (one file per area)
  connectors/        Procore, P6, Outbuild, CMiC - translate their data into models.py
  services/          the rules: cpm.py, underbilling.py (BGI), deliveries.py (Granted),
                     status_report.py (cross-checks), seed.py (demo data)
  static/            the website: index.html, css/, js/ (core, ui, shell, views)
tests/               pytest - run `python -m pytest`
docs/                architecture, design system, roadmap
```

## Develop

```bash
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m ajaxos --reload                            # restarts when Python files change
python -m pytest                                     # all tests (offline, uses demo data)
```

Delete `data/ajaxos.db` to start over with fresh demo data. Copy `.env.example` to `.env` to change settings.

Every code file starts with a plain-English ("explain it like I'm five") summary, and comments explain *why*, not just *what*. Keep it that way - see [CLAUDE.md](CLAUDE.md) for the house rules.

## Going live

1. Turn demo mode off (`AJAXOS_DEMO_MODE=0`) and set a real `AJAXOS_SECRET_KEY`. Nothing made-up is added, and tools
   whose system isn't connected yet show "to be implemented". Name the first admins in `AJAXOS_ADMIN_EMAILS` and give
   them a one-time `AJAXOS_SETUP_CODE` (a server secret) to choose their password with; they add everyone else on
   Users & Permissions. On the Azure demo site, `deploy/azure/go-live.sh` does all of this (see [docs/DEPLOY.md](docs/DEPLOY.md)).
2. Point `AJAXOS_DATABASE_URL` at Postgres / Azure SQL.
3. Add connector credentials (see `.env.example`) - each connector shows "Connected" on the Integrations page.
   CMiC comes from Ajax's Google BigQuery data mart, **read-only**: setup and the four locks are in [docs/BIGQUERY.md](docs/BIGQUERY.md).
4. Put it behind HTTPS and Microsoft Entra ID sign-in (on the roadmap) and set `AJAXOS_SECURE_COOKIES=1`.

## This repository is public

Never commit real project data, exports, schedules, PDFs, emails, `.env` files or credentials. `.gitignore` blocks the usual file types and the demo data is fictional.
