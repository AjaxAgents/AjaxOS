<!-- summary: how the server starts, its settings, and the safety rules on every request -->
## The server's front door

### Starting up

`python -m ajaxos` runs [main](@ajaxos/__main__.py:main), which reads the address and port, opens a browser tab
and starts the web server. The server itself is built by [create_app](@ajaxos/main.py:create_app): it adds the
safety guard, plugs in every area's routes (one `router` per file in `ajaxos/api/`), and serves the website
files. When it first starts, [lifespan](@ajaxos/main.py:lifespan) creates any missing database tables and, on an
empty database, fills in [the demo data](#demo-data).

On Windows, people who can install Python double-click [start.bat](@start.bat); on Mac/Linux it's
[start.sh](@start.sh). IT runs the server as a container built from the [Dockerfile](@Dockerfile). People who
can't install anything use [the browser preview](#the-browser-preview).

### Settings

Every knob lives in one place: [Settings](@ajaxos/config.py:Settings). Each setting is read from an
**environment variable** (a value the computer hands the program when it starts), with a safe default. A local
`.env` file can hold them during development: [_load_dotenv](@ajaxos/config.py:_load_dotenv) reads it, and
[.env.example](@.env.example) lists every one with a comment. Nothing secret is ever written into the code, and
`.env` is never committed.

Some settings worth knowing:

- `AJAXOS_DEMO_MODE`: fill an empty database with made-up projects (on by default). Off is
  [live mode](#live-mode-no-demo-data).
- `AJAXOS_ADMIN_EMAILS` and `AJAXOS_SETUP_CODE`: the first administrators of a live site, and the one-time code they
  use to choose a password ([first sign-in](#first-sign-in-setup-codes)).
- `AJAXOS_CMIC_EMAIL_DOMAINS`: which email addresses count as "company email" for CMiC data
  (default `ajaxbuildingcompany.com,ajaxbuilding.com`).
- The connector credentials (Procore, P6, BigQuery). Without them each connector reports "demo" or "off".

### Two safety rules on every request

[SecurityMiddleware](@ajaxos/main.py:SecurityMiddleware) wraps the whole server. Every request passes through it:

1. **The safety header.** Any request that would change something (save, delete) must carry the header
   `X-AjaxOS: 1`. Another website can't add that header to a request it tricks your browser into sending, so this
   stops "cross-site request forgery". The website's [request function](@ajaxos/static/js/core/api.js:request)
   always adds it.
2. **Safety headers on every reply.** The most important is the [content security policy](@ajaxos/main.py:CSP):
   the browser may only run scripts and load files that come from AjaxOS itself. Even if someone typed HTML into
   an RFI, it couldn't load anything from outside. Replies also say how long they may be kept: API answers are
   never stored, and website files are re-checked on every visit, so everyone sees changes straight away.

The guard is written as plain "ASGI" (the low-level way Python web servers pass requests along) rather than
FastAPI's shortcut, so it runs in [the browser preview](#the-browser-preview) too.

### The database connection

[db.py](@ajaxos/db.py) opens the database. By default it's SQLite, a single file in `data/ajaxos.db` that needs
no installation; production can point `AJAXOS_DATABASE_URL` at Postgres or Azure SQL. Each request borrows one
database session from [get_session](@ajaxos/db.py:get_session) and gives it back when it's done.
[init_db](@ajaxos/db.py:init_db) creates the tables, and [add_missing_columns](@ajaxos/db.py:add_missing_columns)
adds any new column that the code has but an older database doesn't. That's why new fields must have a
default: existing rows need a value.
