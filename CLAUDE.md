# CLAUDE.md - AjaxOS house rules

Read this before changing anything. Several people (and several Claude sessions) work in this repo at once;
these rules keep the code readable and the pieces fitting together. Product overview: README.md.
How it fits together: docs/ARCHITECTURE.md. Look and feel: docs/DESIGN.md. What's next: docs/ROADMAP.md.

## Layout
- `ajaxos/` Python package (3.11+). FastAPI app in `main.py`; settings in `config.py` (env vars only).
- `ajaxos/models.py` - THE data model. Every connector writes into it; every page reads from it. Money is integer
  **cents**, durations are **working days**, every synced record keeps `source`, `source_id`, `synced_at`.
- `ajaxos/registry.py` - every tool (live or under construction), its menu group, data source and role permissions.
  The menus AND the server's permission guards both read this, so they can't disagree.
- `ajaxos/api/` one router per area. `ajaxos/services/` pure business rules. `ajaxos/connectors/` vendor clients.
- `ajaxos/static/` the website. Plain ES modules, **no build step, no npm, no CDN**. `js/core` (dom, api, router,
  store), `js/ui` (overlays, table, charts, dnd, form, icons), `js/shell` (top bar, rail, palette, page header),
  `js/views` (one module per tool). Styles: `css/tokens.css` -> `base.css` -> `shell.css` -> `components.css` -> `views.css`.
- `tests/` pytest, offline, runs against a throw-away demo database.

## Commands
- `python -m ajaxos --reload` - run at http://127.0.0.1:8800 (demo data by default).
- `python -m pytest` - all tests. Keep them green.
- `python scripts/cheatsheet.py` - rebuild the CheatSheet (`CheatSheet.md` + `static/cheatsheet.json`) after ANY code change;
  `--missing` lists functions with no explanation. A test fails when it's stale. On a merge conflict in either file, rerun it.
- `python scripts/vendor_icons.py <lucide/package/icons>` - regenerate `static/js/ui/icons.js` after adding an icon name.
- `python scripts/bigquery_schema.py --project P --dataset D` - list BigQuery tables/columns (names only, no data) for the CMiC field map.
- Delete `data/ajaxos.db` for fresh demo data.
- `python scripts/build_preview.py` - build the in-browser preview (`build/preview/`): the same code running on
  Pyodide with no server. Keep backend code Pyodide-friendly: no threads, no C-only dependencies, no OpenSSL-only
  hashlib calls outside `security.py`. `preview/bridge.py` hands API calls straight to the ASGI app.
- `docker build -t ajaxos .` - the server container IT deploys (see docs/DEPLOY.md).

## Conventions (do not break)
- **Comments:** every file opens with an ELI5 summary of what it's for, and every function, method and class has a
  one-line plain-English explanation (docstring, or `/** */` / `//` right above it in JS). Comment the *why*. When you
  change code, update the comment above it so the two still agree.
- **CheatSheet:** every feature has a chapter in `docs/cheatsheet/` written for non-programmers, linking words to code by
  name (`[guard](@ajaxos/security.py:require)`, never line numbers). New tool -> list its id in a chapter's
  `<!-- tools: ... -->` line. Then run `python scripts/cheatsheet.py`.
- **Rules are code with IDs.** Business rules live in `services/` with an ID (E1, R05, SCH-2, SRH-3, SC-1, BQ-4, ACC-2...) and a test. The BGI
  rules mirror BGI's `docs/RULES.md`; the delivery rules mirror Granted's `docs/business-rules.md`. Never estimate a
  number that should come from a source record or a published formula.
- **Every API route is behind a guard:** `Depends(require("<tool_id>", "read"|"write"))`, and project data is
  loaded through `load_project(db, user, pid)` (checks team membership). Write routes call `audit(...)`.
- **BigQuery is read-only, four locks deep** (`connectors/bigquery.py`, docs/BIGQUERY.md): read-only scope, service
  accounts only, refuse accounts that can change tables, SELECT-only guard + query cap. Only the five read calls in that
  file may touch the client (a test enforces it). Never pass user-typed SQL to it. Project/dataset IDs stay out of the repo.
- **Schema changes are add-only.** New model fields need a default; `db.add_missing_columns()` adds them to existing
  databases (including the browser preview's saved one). Never rename or drop a column in place.
- **CMiC data is email-gated.** Tools that show CMiC data carry `gate="cmic"` in the registry: only company emails
  (`AJAXOS_CMIC_EMAIL_DOMAINS`) or an admin's per-person override get in (`registry.gate_open`). New CMiC tools get the gate.
- **Money is role-gated.** Roles without Budget access never receive job-cost figures (see `api/reports.py:redact`
  and `api/projects.py:project_card`). Add new money fields to those redactions.
- **CSRF:** mutating requests must send `X-AjaxOS: 1` (the frontend `api.js` does this). Don't remove the check.
  Middleware is plain ASGI (`main.py:SecurityMiddleware`), not `@app.middleware`, so it also runs in the browser preview.
- **Asset paths are relative** (`static/...`, not `/static/...`) so the same files work on the server and in the preview.
- **Frontend safety:** build HTML only with the `html` tagged template (auto-escapes). Use `raw()` only for markup
  you wrote (icons). No inline `onclick=` (the CSP blocks it). No third-party scripts or fonts from a CDN.
- **Listeners:** a view attaches listeners to its own `.page` element (re-created each render), never to `#main`.
  Return a cleanup function from `render()` if you add window-level listeners.
- **Live mode** (`AJAXOS_DEMO_MODE=0`): never add made-up data. A tool opens only when the system it needs is connected
  (`registry.tool_status`, used by both the menus and `require()`); otherwise it shows the hazard tape with what it's
  waiting for. New tools fed by an outside system get that for free via `source` (or `needs=`). Accounts start with no
  password and are set up with one-time codes (`services/accounts.py`, ACC-1..6); never add a shared or default password.
- **Under construction:** any button can open the hazard-tape popup with `data-uc="Feature name"` (optional
  `data-uc-note`, `data-uc-source`). Unbuilt tools are `status="construction"` in the registry.
- **Design:** use tokens from `css/tokens.css`; colours carry meaning (red = critical/overdue, amber = at risk,
  green = passed). Chart series colours are `--series-1..3` (colour-blind validated). Sentence case, no ALL CAPS labels.
- **Preferences** (layouts, columns, pins, theme) go through `store.setPref(key, value)` - saved per user server-side.
- **Public repo:** no real project data, exports, PDFs, emails, `.env` or credentials. Demo data is fictional.

## How to...
- **Add a tool:** add a `Tool(...)` to `registry.py`; add API routes in `api/` with guards; add `static/js/views/<tool>.js`
  exporting `render(ctx)`; map it in `VIEWS` in `static/js/app.js`; flip `status="live"`; add tests; write its CheatSheet chapter.
- **Add a dashboard widget:** add an entry to `WIDGETS` in `static/js/views/home.js` (and optionally to `DEFAULTS`).
- **Add a status-report check:** add to `run_checks()` in `services/status_report.py` with an ID and the systems it compares.
- **Wire a connector:** implement `sync_project()` in `connectors/<vendor>.py`, upsert by `(source, source_id)`,
  call `recompute_project()` after schedule syncs. Credentials come from `config.py` only.

## Workflow
Branch -> PR -> tests green -> merge. Small PRs with a clear description. Note anything you couldn't verify.
