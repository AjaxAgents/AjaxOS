# AjaxOS CheatSheet

Every part of AjaxOS explained like you're five, with links straight to the code it's talking about.
Click any underlined word to open the exact lines it describes.

> **Reading this inside AjaxOS is easier:** open **CheatSheet** from the Tools menu (or press the book
> button at the top of any page). The explanation sits on the left and the code it points at opens on the right,
> with the lines lit up, so you never juggle two tabs.

This file is generated. To change it, edit the chapters in [docs/cheatsheet](docs/cheatsheet) and run
`python scripts/cheatsheet.py`. Line links are worked out fresh each time, so they always point at today's code.

## Contents

- [Start here](#start-here): what AjaxOS is, how to read this CheatSheet, and the five words you need
  - [How to read it](#how-to-read-it)
  - [Five words you'll see everywhere](#five-words-youll-see-everywhere)
  - [Keeping this CheatSheet alive](#keeping-this-cheatsheet-alive)
- [How it all fits together](#how-it-all-fits-together): the journey of one click, from your browser to the database and back
  - [The journey of one click](#the-journey-of-one-click)
  - [Where things live](#where-things-live)
  - [The house rules](#the-house-rules)
- [The server's front door](#the-servers-front-door): how the server starts, its settings, and the safety rules on every request
  - [Starting up](#starting-up)
  - [Settings](#settings)
  - [Two safety rules on every request](#two-safety-rules-on-every-request)
  - [The database connection](#the-database-connection)
- [Who can see what](#who-can-see-what): sign-in, roles, project teams, the CMiC company-email lock, hidden money and the audit trail
  - [Signing in](#signing-in)
  - [First sign-in: setup codes](#first-sign-in-setup-codes)
  - [Too many wrong tries](#too-many-wrong-tries)
  - [Roles and the tool registry](#roles-and-the-tool-registry)
  - [Project teams](#project-teams)
  - [The CMiC company-email lock](#the-cmic-company-email-lock)
  - [Money is hidden from roles without Budget](#money-is-hidden-from-roles-without-budget)
  - [The audit trail](#the-audit-trail)
  - [Users & Permissions (admin page)](#users--permissions-admin-page)
- [Where everything is stored](#where-everything-is-stored): the tables everything is stored in, and the rules that keep them tidy
  - [The tables, by area](#the-tables-by-area)
  - [Three tidy habits](#three-tidy-habits)
  - [Adding a field safely](#adding-a-field-safely)
- [The website's frame](#the-websites-frame): the one page, the address bar, the shell, and the building blocks every tool page uses
  - [Pages without page loads](#pages-without-page-loads)
  - [What the website remembers](#what-the-website-remembers)
  - [Talking to the server](#talking-to-the-server)
  - [Drawing HTML safely](#drawing-html-safely)
  - [The shell: top bar and rail](#the-shell-top-bar-and-rail)
  - [Building blocks every page shares](#building-blocks-every-page-shares)
  - [Looks: colours that mean something](#looks-colours-that-mean-something)
- [Portfolio and Project Home](#portfolio-and-project-home): the company's front page and each project's customizable dashboard
  - [Portfolio: every job on one screen](#portfolio-every-job-on-one-screen)
  - [Project Home: your own dashboard](#project-home-your-own-dashboard)
- [Schedule and Look-Ahead](#schedule-and-look-ahead): the Gantt chart, the look-ahead, and the critical-path maths behind them
  - [The Gantt chart](#the-gantt-chart)
  - [The critical-path maths (what P6 does when you press F9)](#the-critical-path-maths-what-p6-does-when-you-press-f9)
  - [Look-Ahead: the next 3 or 6 weeks](#look-ahead-the-next-3-or-6-weeks)
- [Submittals and RFIs](#submittals-and-rfis): submittal and RFI registers, tied to the schedule so you know when each one is needed
  - [Submittals](#submittals)
  - [RFIs](#rfis)
- [Submittal & RFI Health](#submittal--rfi-health): which open submittals and RFIs threaten the work they feed, ranked by urgency
  - [What you see](#what-you-see)
  - [The rules](#the-rules)
  - [Where the data comes from](#where-the-data-comes-from)
  - [Saved reviews](#saved-reviews)
- [Field tools](#field-tools): the superintendent's day: daily logs, the delivery gate board, inspections and AHJ portals
  - [Daily Log](#daily-log)
  - [Deliveries: the gate board](#deliveries-the-gate-board)
  - [Inspections](#inspections)
  - [AHJ Portals](#ahj-portals)
- [Budget, Change Orders and Billing](#budget-change-orders-and-billing): budget by cost code, owner change orders, and billing & cash by month
  - [Budget](#budget)
  - [Change Orders](#change-orders)
  - [Billing & Cash](#billing--cash)
- [Underbilling](#underbilling): the month-end Adjusted Underbillings schedule, built from CMiC's export with the BGI rules
  - [Loading a month-end](#loading-a-month-end)
  - [Don't trust the file: re-do every formula](#dont-trust-the-file-re-do-every-formula)
  - [Building the schedule](#building-the-schedule)
  - [Checking an issued schedule](#checking-an-issued-schedule)
  - [Downloading](#downloading)
- [CMiC Data and My CMiC Jobs](#cmic-data-and-my-cmic-jobs): every CMiC job with a dropdown for every way to slice it, and your own job list and reports
  - [CMiC Data: every job, sliced any way you like](#cmic-data-every-job-sliced-any-way-you-like)
  - [My CMiC Jobs: just the jobs you care about](#my-cmic-jobs-just-the-jobs-you-care-about)
  - [Reports on the jobs you pick](#reports-on-the-jobs-you-pick)
- [Status Report](#status-report): one report built from every system, fact-checked, on demand or monthly
  - [Building it](#building-it)
  - [The fact-check](#the-fact-check)
  - [Snapshots](#snapshots)
- [Monthly Scorecard](#monthly-scorecard): the monthly deliverables checklist per project, its history and the regional view
  - [What you see](#what-you-see-1)
  - [The rules](#the-rules-1)
- [Directories](#directories): who's who on each job, and every firm Ajax works with
- [Talking to other systems](#talking-to-other-systems): how AjaxOS pulls data in from Procore, P6, Outbuild and CMiC, and the Integrations page
  - [What every connector does](#what-every-connector-does)
  - [The connectors](#the-connectors)
  - [The Integrations page](#the-integrations-page)
- [BigQuery: read-only, four locks deep](#bigquery-read-only-four-locks-deep): how AjaxOS reads the CMiC data mart without ever being able to change it
  - [The locks](#the-locks)
  - [Only five doors](#only-five-doors)
  - [For admins](#for-admins)
- [Demo data](#demo-data): the made-up projects, people and CMiC months that fill an empty AjaxOS
  - [Live mode: no demo data](#live-mode-no-demo-data)
- [The browser preview](#the-browser-preview): the whole of AjaxOS running inside one browser tab, with nothing installed
  - [Building it](#building-it-1)
  - [Starting it](#starting-it)
- [This CheatSheet](#this-cheatsheet): how this CheatSheet is written, built, checked and shown beside the code
  - [Writing it](#writing-it)
  - [Building it](#building-it-2)
  - [Keeping it honest](#keeping-it-honest)
  - [Reading it beside the code](#reading-it-beside-the-code)
- [Tests, scripts and shipping](#tests-scripts-and-shipping): the automatic checks, the build pipeline, and how changes are shipped
  - [Tests](#tests)
  - [Shipping a change](#shipping-a-change)
  - [The demo site on Azure](#the-demo-site-on-azure)
  - [Helper scripts](#helper-scripts)
- [Tools on the way](#tools-on-the-way): the tools that are planned but not built yet, and the hazard tape
- [Every business rule by ID](#every-business-rule-by-id): every business rule ID in one table, with where it lives
- [Words you'll see](#words-youll-see): construction, finance and software words in plain English
  - [Construction and finance](#construction-and-finance)
  - [Software](#software)
- [Every file](#every-file): one line on what each file is for
- [Every function](#every-function): each function's own explanation, linked to its code

## Start here

AjaxOS is one website for every Ajax Building Company job. Before it, a project team bounced between
Primavera P6 or Outbuild (the schedule), Procore (submittals, RFIs, daily logs), CMiC (money) and a pile of
spreadsheets. AjaxOS pulls all of that into one place, checks that the systems agree with each other, and shows
each person only the tools their job needs.

This CheatSheet explains every part of it in plain words. You don't need to know how to program. Whenever a
sentence mentions a piece of code, the words are a link: click them and you see the exact lines being talked about.

### How to read it

- **Inside AjaxOS** (the easiest way): open **CheatSheet** from the Tools menu, or press the little book button
  at the top right of any page to jump straight to that page's chapter. The explanation stays on the left and
  the code opens on the right with the lines lit up. Use the arrows (or the `[` and `]` keys) to walk through
  every code link in order, and drag the line between the two sides to make either one bigger.
- **On GitHub**: open `CheatSheet.md` at the top of the repository. Every link there opens the file at the
  exact lines. (GitHub can only show one thing at a time, which is why the in-app reader exists.)

> Every chapter follows the same pattern: what the tool is for, what you see on the screen, what happens
> behind the scenes, and the rules it follows. The last two chapters list [every file](#every-file) and
> [every function](#every-function), each with the explanation written right above it in the code.

### Five words you'll see everywhere

- **The website** (or "the frontend") is what runs in your browser: the pages, buttons and tables. It lives in
  [ajaxos/static](ajaxos/static/index.html).
- **The server** (or "the backend") is the program that holds the data and answers the website's questions. It
  starts in [main.py](ajaxos/main.py#L117-L139).
- **The API** is the list of questions the website may ask the server, like "give me project 12's RFIs". Each
  question is a **route**, for example [the RFI list](ajaxos/api/pm.py#L154-L159).
- **The database** is where everything is stored, in tables like a spreadsheet. Every table is described in
  [models.py](ajaxos/models.py).
- **A connector** is how AjaxOS talks to another company's system (Procore, P6, CMiC). They live in
  [ajaxos/connectors](ajaxos/connectors/base.py#L37-L100).

### Keeping this CheatSheet alive

The chapters are plain text files in `docs/cheatsheet/`, one per topic. When someone changes AjaxOS they
update the matching chapter and run [the CheatSheet builder](scripts/cheatsheet.py#L681-L709), which works out
fresh line numbers for every link. A [test](tests/test_cheatsheet.py) fails if the CheatSheet is out of date,
if a link points at something that no longer exists, or if a new function has no explanation. So it can't
quietly drift away from the code. [This CheatSheet](#this-cheatsheet) has the details.

[Back to contents](#contents)

## How it all fits together

Think of AjaxOS as a restaurant. The **website** is the dining room: menus, tables, waiters. The **server** is the
kitchen: it keeps the ingredients (the database) and cooks answers. The **API** is the order slip passed
between them. **Connectors** are the delivery trucks that bring ingredients in from other suppliers (Procore,
P6, CMiC). Nobody in the dining room walks into the kitchen; everything goes through an order slip, and the
kitchen checks every slip before it cooks.

### The journey of one click

Say a project manager opens the RFIs page of project 12. Here's what happens, step by step:

1. The address bar changes to `#/p/12/rfis`. The [router](ajaxos/static/js/core/router.js#L17-L25) reads
   that address and works out "project 12, tool rfis".
2. [The website's start-up file](ajaxos/static/js/app.js#L100-L135) checks the tool exists and that this person
   may open it, then loads [the RFIs page](ajaxos/static/js/views/rfis.js#L24-L143).
3. The page asks the server for the list with [api.get](ajaxos/static/js/core/api.js#L19-L44). Every request
   carries the person's sign-in cookie and a safety header.
4. On the server, the request first passes [the security middleware](ajaxos/main.py#L44-L90), which
   refuses changes that lack the safety header and stamps safety rules on every reply.
5. It reaches [the RFI route](ajaxos/api/pm.py#L154-L159). Before the route runs, its
   [guard](ajaxos/security.py#L153-L174) checks the person's role may read RFIs, and
   [load_project](ajaxos/security.py#L192-L200) checks they're on project 12's team.
6. The route reads the RFIs from the database (the [RFI table](ajaxos/models.py#L252-L276)), adds what AjaxOS works
   out itself (days open, overdue, which schedule activity it affects) in
   [rfi_out](ajaxos/api/pm.py#L144-L151), and sends the list back.
7. The page draws the table with [DataTable](ajaxos/static/js/ui/table.js#L31-L240), using
   [the html template](ajaxos/static/js/core/dom.js#L34-L38) so nothing typed into an RFI can ever run as code.

Every page in AjaxOS follows this same path. Learn it once and you can follow any feature.

### Where things live

| Folder | What's in it |
| --- | --- |
| `ajaxos/` | The server: [settings](ajaxos/config.py#L83-L171), [the data model](ajaxos/models.py), [who may use what](ajaxos/registry.py), [sign-in and permissions](ajaxos/security.py) |
| `ajaxos/api/` | One file of routes per area, like [field.py](ajaxos/api/field.py) for daily logs, deliveries and inspections |
| `ajaxos/services/` | The business rules, kept apart from the routes so they can be tested on their own, like [the delivery rules](ajaxos/services/deliveries.py#L57-L137) |
| `ajaxos/connectors/` | Talking to Procore, P6, Outbuild and CMiC |
| `ajaxos/static/` | The website: [the one HTML page](ajaxos/static/index.html), styles, and [one script per tool](ajaxos/static/js/app.js#L22-L47) |
| `preview/` | The [browser preview](#the-browser-preview), which runs the whole thing without a server |
| `scripts/` | Helper programs: [build the preview](scripts/build_preview.py#L118-L188), [build this CheatSheet](scripts/cheatsheet.py#L592-L669), [list BigQuery tables](scripts/bigquery_schema.py#L29-L68) |
| `tests/` | Automatic checks that run on every change |

### The house rules

The rules every contributor follows are in [CLAUDE.md](CLAUDE.md). The important ones, in plain words:

- **Money is stored in cents**, never as decimals, so sums never come out a penny off. Durations are in
  **working days**.
- **Every business rule has an ID** (like E1 or R05) and a test. The [rules chapter](#every-business-rule-by-id)
  lists them all.
- **Every route has a guard**, and every change is written to [the audit trail](ajaxos/api/common.py#L28-L30).
- **Never guess a number** that should come from a source record or a published formula.
- **The database only grows**: new columns get a default and are added by
  [add_missing_columns](ajaxos/db.py#L50-L74); nothing is renamed or dropped.
- **No real project data in the repository**: it's public, so the demo data is made up.

[Back to contents](#contents)

## The server's front door

### Starting up

`python -m ajaxos` runs [main](ajaxos/__main__.py#L17-L31), which reads the address and port, opens a browser tab
and starts the web server. The server itself is built by [create_app](ajaxos/main.py#L117-L139): it adds the
safety guard, plugs in every area's routes (one `router` per file in `ajaxos/api/`), and serves the website
files. When it first starts, [lifespan](ajaxos/main.py#L93-L114) creates any missing database tables and, on an
empty database, fills in [the demo data](#demo-data).

On Windows, people who can install Python double-click [start.bat](start.bat); on Mac/Linux it's
[start.sh](start.sh). IT runs the server as a container built from the [Dockerfile](Dockerfile). People who
can't install anything use [the browser preview](#the-browser-preview).

### Settings

Every knob lives in one place: [Settings](ajaxos/config.py#L83-L171). Each setting is read from an
**environment variable** (a value the computer hands the program when it starts), with a safe default. A local
`.env` file can hold them during development: [_load_dotenv](ajaxos/config.py#L22-L36) reads it, and
[.env.example](.env.example) lists every one with a comment. Nothing secret is ever written into the code, and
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

[SecurityMiddleware](ajaxos/main.py#L44-L90) wraps the whole server. Every request passes through it:

1. **The safety header.** Any request that would change something (save, delete) must carry the header
   `X-AjaxOS: 1`. Another website can't add that header to a request it tricks your browser into sending, so this
   stops "cross-site request forgery". The website's [request function](ajaxos/static/js/core/api.js#L19-L44)
   always adds it.
2. **Safety headers on every reply.** The most important is the [content security policy](ajaxos/main.py#L32-L35):
   the browser may only run scripts and load files that come from AjaxOS itself. Even if someone typed HTML into
   an RFI, it couldn't load anything from outside. Replies also say how long they may be kept: API answers are
   never stored, and website files are re-checked on every visit, so everyone sees changes straight away.

The guard is written as plain "ASGI" (the low-level way Python web servers pass requests along) rather than
FastAPI's shortcut, so it runs in [the browser preview](#the-browser-preview) too.

### The database connection

[db.py](ajaxos/db.py) opens the database. By default it's SQLite, a single file in `data/ajaxos.db` that needs
no installation; production can point `AJAXOS_DATABASE_URL` at Postgres or Azure SQL. Each request borrows one
database session from [get_session](ajaxos/db.py#L77-L80) and gives it back when it's done.
[init_db](ajaxos/db.py#L42-L47) creates the tables, and [add_missing_columns](ajaxos/db.py#L50-L74)
adds any new column that the code has but an older database doesn't. That's why new fields must have a
default: existing rows need a value.

[Back to contents](#contents)

## Who can see what

AjaxOS has four locks, checked in this order: are you signed in, does your role allow this tool, are you on
this project's team, and (for CMiC data) are you signed in with a company email.

### Signing in

The sign-in page is [login.js](ajaxos/static/js/views/login.js#L24-L116). It sends your email and password to
[login](ajaxos/api/auth.py#L54-L68). Passwords are never stored as typed: [hash_password](ajaxos/security.py#L40-L44)
scrambles each one with a random "salt" using scrypt, a method designed to be slow to crack, and
[verify_password](ajaxos/security.py#L47-L57) scrambles what you type the same way and compares. If they
match, [start_session](ajaxos/security.py#L113-L122) creates a [LoginSession](ajaxos/models.py#L67-L73)
and your browser gets a cookie holding its random token. The cookie can't be read by scripts on the page.

Wrong email and wrong password get the same message, so nobody can use the form to find out who has an account.
They even take the same time: for an unknown email, [waste_a_check](ajaxos/security.py#L63-L69) does a full
password check against a throw-away scramble. On every request, [current_user](ajaxos/security.py#L141-L150)
looks the cookie up and answers "please sign in" if it's missing or expired. Signing out
([logout](ajaxos/api/auth.py#L99-L104)) deletes the session.

### First sign-in: setup codes

A live site has no shared password, so new people start with **no password at all**
([verify_password](ajaxos/security.py#L47-L57) never matches an empty one). To choose one they need a
one-time **setup code**, and the rules for it live in [accounts.py](ajaxos/services/accounts.py), each with an ID:

- **ACC-1:** an admin adds a person on Users & Permissions ([add_user](ajaxos/api/admin.py#L86-L105)) and is shown a
  code like `K7QM-2XRA-9DPW` once ([new_setup_code](ajaxos/services/accounts.py#L54-L57)). It works once, for
  7 days. AjaxOS keeps only a scramble of it ([code_hash](ajaxos/services/accounts.py#L49-L51)), never the code.
- **ACC-2:** the very first admin of a site has nobody to give them a code. Their email is in the `AJAXOS_ADMIN_EMAILS`
  setting, which makes [ensure_admins](ajaxos/services/accounts.py#L130-L146) create their account at start-up,
  and they use the server's own code (`AJAXOS_SETUP_CODE`, a server secret,
  [server_code_ok](ajaxos/services/accounts.py#L96-L100)). It only works for a listed admin, and only once per
  code: after they've used it, that same code never works for them again. If the only admin is ever locked out, the
  operator puts a new code on the server and they use that.
- **ACC-3:** a password is at least 12 characters and isn't the email address
  ([password_problem](ajaxos/services/accounts.py#L103-L111)).
- **ACC-5:** an admin can give someone a **new code** ([new_setup_code route](ajaxos/api/admin.py#L108-L120)),
  e.g. when they forgot their password. That is a reset: [issue_setup_code](ajaxos/services/accounts.py#L71-L84)
  removes the old password and [signs them out everywhere](ajaxos/security.py#L135-L138). Admins can't
  reset themselves, so nobody locks themselves out.

On the sign-in page, "First time here? Use a setup code" switches the form to email + code + new password and sends
it to [setup](ajaxos/api/auth.py#L78-L96), which checks the code with
[setup_code_ok](ajaxos/services/accounts.py#L87-L93), saves the password with
[finish_setup](ajaxos/services/accounts.py#L114-L121) and signs the person straight in. The admin never learns
the password.

### Too many wrong tries

**ACC-4:** after 8 wrong passwords or setup codes for one email within 15 minutes, that email has to wait. The
counting is done by a [Throttle](ajaxos/security.py#L72-L107), like a phone that locks after too many wrong PINs.
It lives in the server's memory, which is fine because AjaxOS runs as one process.

### Roles and the tool registry

Every person has one **role**: administrator, executive, project manager, superintendent, scheduler or viewer.
The [ROLES](ajaxos/registry.py#L26-L33) list describes them.

Every tool is listed once in [the registry](ajaxos/registry.py#L64-L152) with the level each role gets: none, read,
write or admin. [permission](ajaxos/registry.py#L190-L201) looks it up. The clever part is that **the menus and
the server read the same list**: the website draws its Tools menu from [tools_for](ajaxos/registry.py#L249-L267),
and the server's guard checks [user_allows](ajaxos/registry.py#L244-L246). So a menu can never show a door
the server won't open, or the other way round.

Every route is protected by a guard made by [require](ajaxos/security.py#L153-L174), like
`Depends(require("rfis", "write"))`. The [guard](ajaxos/security.py#L160-L172) answers 403 ("not allowed")
before the route even starts if your role isn't high enough, or if the tool isn't turned on yet
([tool_status](ajaxos/registry.py#L178-L183), see [live mode](#live-mode-no-demo-data)).

### Project teams

Admins and executives see every project ([sees_all_projects](ajaxos/security.py#L180-L182)). Everyone
else sees only projects whose team they're on, listed in [ProjectMember](ajaxos/models.py#L173-L177).
Project routes never read a project directly: they call [load_project](ajaxos/security.py#L192-L200), which
answers "not found" if you're not on the team. It says "not found" rather than "forbidden" so outsiders can't
even learn the project exists.

### The CMiC company-email lock

CMiC data comes from the company's data mart, and the connection to it sees every job. So the CMiC tools
(Underbilling, CMiC Data, My CMiC Jobs) carry an extra lock in the registry: `gate="cmic"`. The lock is checked by
[gate_open](ajaxos/registry.py#L218-L232):

- If an admin set your CMiC access to **Always** or **Never**, that wins.
- Otherwise you pass only if your sign-in email ends in an approved company domain, compared exactly by
  [email_domain](ajaxos/registry.py#L209-L215). `pat@ajaxbuildingcompany.com` passes;
  `pat@ajaxbuildingcompany.com.evil.example` and `ajaxbuildingcompany.com` (no @) don't.

The lock sits on top of the role: [user_permission](ajaxos/registry.py#L235-L241) gives "none" when the
lock is shut, whatever the role says. When the role would allow it but the email doesn't, the guard says so
plainly ("CMiC data is only for people signed in with an Ajax company email"). The approved domains come from
the `AJAXOS_CMIC_EMAIL_DOMAINS` [setting](ajaxos/config.py#L83-L171).

### Money is hidden from roles without Budget

Superintendents, schedulers and viewers can't open Budget, so they must never receive job-cost figures, even
inside other pages. The project cards drop money fields for them in [project_card](ajaxos/api/projects.py#L30-L64),
and the status report removes them with [redact](ajaxos/api/reports.py#L26-L39). Any new money field must be added
to those two places.

### The audit trail

Every change is written down by [audit](ajaxos/api/common.py#L28-L30): who, what, which project, and what changed.
Edits copy only allowed fields with [apply_changes](ajaxos/api/common.py#L33-L40), which also returns
exactly what changed so the note is precise. The notes are [AuditEvent](ajaxos/models.py#L89-L98) rows; admins
read them on the Users & Permissions page.

### Users & Permissions (admin page)

[renderUsers](ajaxos/static/js/views/admin.js#L171-L279) shows three things:

- **Everyone who can sign in**, from [users](ajaxos/api/admin.py#L62-L67). Admins can change a person's role or
  CMiC access (by email domain, always, or never) with [change_user](ajaxos/api/admin.py#L129-L149). Each change
  is audited. **Add person** and **New code** hand out [setup codes](#first-sign-in-setup-codes); the Sign-in column
  shows who is active, who holds an unused code, and who has no password yet.
- **The role-by-tool grid**, from [permission_matrix](ajaxos/registry.py#L270-L276). Tools behind the CMiC
  lock carry a "company email" tag.
- **The audit trail**, from [audit_log](ajaxos/api/admin.py#L152-L158).

[Back to contents](#contents)

## Where everything is stored

All of AjaxOS's information lives in tables described in [models.py](ajaxos/models.py). Each table is a Python
class; each field is a column. Every connector writes into these same tables, and every page reads from them. That
shared shape is what lets AjaxOS compare Procore with P6 with CMiC.

### The tables, by area

- **People and access:** [User](ajaxos/models.py#L42-L64), [LoginSession](ajaxos/models.py#L67-L73),
  [Preference](ajaxos/models.py#L76-L86) (your saved layouts and choices), [AuditEvent](ajaxos/models.py#L89-L98),
  [Notification](ajaxos/models.py#L101-L112).
- **Companies and jobs:** [Company](ajaxos/models.py#L118-L127), [Contact](ajaxos/models.py#L130-L138),
  [Project](ajaxos/models.py#L144-L170) (which also holds the job's ID in Procore, P6 and CMiC),
  [ProjectMember](ajaxos/models.py#L173-L177).
- **Schedule:** [Activity](ajaxos/models.py#L183-L210) and [ActivityLink](ajaxos/models.py#L213-L221) ("B can't
  start until A finishes").
- **Project management:** [Submittal](ajaxos/models.py#L227-L249), [RFI](ajaxos/models.py#L252-L276).
- **Field:** [DailyLog](ajaxos/models.py#L282-L294), [ManpowerEntry](ajaxos/models.py#L297-L307),
  [Delivery](ajaxos/models.py#L310-L329), [AHJ](ajaxos/models.py#L332-L340), [Inspection](ajaxos/models.py#L343-L360).
- **Money:** [BudgetLine](ajaxos/models.py#L366-L378), [ChangeOrder](ajaxos/models.py#L381-L393),
  [BillingPeriod](ajaxos/models.py#L396-L410).
- **CMiC month-ends:** [CmicExportLoad](ajaxos/models.py#L520-L537), [CmicJobRecord](ajaxos/models.py#L540-L551),
  [IssuedSchedule](ajaxos/models.py#L554-L563), [CmicReport](ajaxos/models.py#L566-L579).
- **Reports and reviews:** [ReportSnapshot](ajaxos/models.py#L432-L441), [HealthImport](ajaxos/models.py#L447-L461),
  [HealthSnapshot](ajaxos/models.py#L464-L482), [ScorecardItem](ajaxos/models.py#L488-L498),
  [ScorecardEntry](ajaxos/models.py#L501-L514).
- **Connector runs:** [SyncRun](ajaxos/models.py#L416-L426).

### Three tidy habits

1. **Money is whole cents.** A field like `contract_value_cents` holds 123456 for $1,234.56. Adding up thousands of
   cents never loses a penny, unlike decimals. The website turns cents back into dollars only when showing them,
   with [money](ajaxos/static/js/core/dom.js#L80).
2. **Durations are working days.** The schedule counts Monday to Friday. [to_index](ajaxos/services/cpm.py#L33-L37)
   numbers working days so the maths is simple subtraction.
3. **Every synced record remembers where it came from.** [SourceMixin](ajaxos/models.py#L31-L36) gives records a
   `source` (procore, p6, cmic, ajaxos), the `source_id` in that system, and `synced_at`. A connector updates the
   record with the same `(source, source_id)` instead of making a duplicate.

### Adding a field safely

The database can only grow. To add a field, give it a default in models.py. On start-up,
[add_missing_columns](ajaxos/db.py#L50-L74) notices the new column and adds it to existing databases,
including the one saved inside people's browsers by [the preview](#the-browser-preview). Columns are never renamed
or dropped, because that would break older databases and lose data.

[Back to contents](#contents)

## The website's frame

The whole website is [one HTML page](ajaxos/static/index.html). It loads the styles and starts
[app.js](ajaxos/static/js/app.js#L58-L83). Nothing is "built" or "compiled": the browser runs the script files as
they are. There are no outside libraries and nothing is fetched from the internet, which keeps it fast and safe.

### Pages without page loads

When you click a link like `#/p/12/submittals`, the browser doesn't load a new page. The
[router](ajaxos/static/js/core/router.js#L17-L25) reads the part after `#`, and [route](ajaxos/static/js/app.js#L100-L135)
loads that tool's script from the [VIEWS](ajaxos/static/js/app.js#L22-L47) list and asks it to draw itself. Back and
forward buttons work for free. Links are made with [projectLink](ajaxos/static/js/core/router.js#L44) and
[companyLink](ajaxos/static/js/core/router.js#L46). [setQuery](ajaxos/static/js/core/router.js#L34-L41)
changes the part after `?` (like which RFI is open) without redrawing, so you can share a link to exactly what you see.

Every tool page is a module with a `render(ctx)` function. `ctx` tells it the page element to draw into, the
project, the tool, and `isCurrent()`, which says whether you've already clicked somewhere else while it was loading.

### What the website remembers

The [store](ajaxos/static/js/core/store.js) is a notebook every page can read. After sign-in,
[loadSession](ajaxos/static/js/core/store.js#L33-L41) fetches who you are, your tools menu, your projects and
your saved preferences in one go. [can](ajaxos/static/js/core/store.js#L54-L57) answers "may I do this?" so pages can
hide buttons you can't use (the server checks again anyway).

**Preferences** are how AjaxOS is customizable: your pinned tools, dashboard layout, table columns, theme, filters.
A page calls [setPref](ajaxos/static/js/core/store.js#L69-L74); the change shows at once and is saved to the server
a moment later (so dragging something doesn't send a request per pixel). On the server they're
[Preference](ajaxos/models.py#L76-L86) rows saved by [put_pref](ajaxos/api/meta.py#L60-L69), so they follow you to
another computer.

### Talking to the server

Pages never call the network directly. They use [api.get / post / put](ajaxos/static/js/core/api.js#L19-L44), which
adds the safety header and the cookie, turns errors into readable messages ([ApiError](ajaxos/static/js/core/api.js#L10-L13)),
and sends you to the sign-in page if your session ran out. In the browser preview, the same calls are handed to the
Python app running inside the page by [previewRequest](ajaxos/static/js/core/api.js#L50-L60).

### Drawing HTML safely

Every page writes its HTML with the [html template](ajaxos/static/js/core/dom.js#L34-L38). Anything put inside it with
`${...}` is [escaped](ajaxos/static/js/core/dom.js#L20): `<` becomes `&lt;` and so on, so a subject like
`<script>` shows as text and can never run. Markup we wrote ourselves (icons) is marked safe with
[raw](ajaxos/static/js/core/dom.js#L23). The same file has the number and date formatters every page uses:
[money](ajaxos/static/js/core/dom.js#L80), [pct](ajaxos/static/js/core/dom.js#L95),
[dateLong](ajaxos/static/js/core/dom.js#L137), [timeAgo](ajaxos/static/js/core/dom.js#L145-L151) and friends.
Dates are read as local dates by [parseDate](ajaxos/static/js/core/dom.js#L100-L105), so "Dec 1" never shows as
"Nov 30" because of time zones.

### The shell: top bar and rail

The frame that stays put while pages change is drawn by [buildShell](ajaxos/static/js/shell/shell.js#L109-L146):

- **Top bar:** the company and [project switcher](ajaxos/static/js/shell/shell.js#L212-L243), the
  [Tools menu](ajaxos/static/js/shell/shell.js#L256-L298) (star a tool to pin it), [search](ajaxos/static/js/shell/shell.js#L390-L451)
  (press `/` or Ctrl+K; it searches with [the search route](ajaxos/api/meta.py#L116-L152)),
  [notifications](ajaxos/static/js/shell/shell.js#L369-L387), the [help menu](ajaxos/static/js/shell/shell.js#L324-L332)
  and [your account menu](ajaxos/static/js/shell/shell.js#L301-L313) (dark or light theme, compact rows, reset pinned tools).
- **Rail (left):** your [pinned tools](ajaxos/static/js/shell/shell.js#L36), drawn by
  [renderRail](ajaxos/static/js/shell/shell.js#L160-L199). Drag them into any order or collapse the rail for more room.

### Building blocks every page shares

- **Page header:** [pageHead](ajaxos/static/js/shell/page.js#L22-L36) draws the breadcrumbs, title, the "where this data
  comes from" tag, the page's buttons, and the book button that opens [the page's chapter here](ajaxos/static/js/shell/page.js#L39-L42).
- **Tables:** [DataTable](ajaxos/static/js/ui/table.js#L31-L240) gives every register search,
  [filters](ajaxos/static/js/ui/table.js#L188-L209), group-by, sorting and a
  [column chooser](ajaxos/static/js/ui/table.js#L212-L239), remembered per person.
- **Pop-ups:** [openModal](ajaxos/static/js/ui/overlay.js#L25-L60) (dialogs), [openDrawer](ajaxos/static/js/ui/overlay.js#L106-L132)
  (the panel that slides in from the right), [toast](ajaxos/static/js/ui/overlay.js#L184-L190) (short messages),
  [popover](ajaxos/static/js/ui/overlay.js#L211-L237) and [menu](ajaxos/static/js/ui/overlay.js#L240-L251) (drop-downs),
  [confirmDialog](ajaxos/static/js/ui/overlay.js#L80-L92) ("are you sure?").
- **Forms:** [formModal](ajaxos/static/js/ui/form.js#L47-L63) builds a form dialog from a list of fields, checks
  required ones, and shows the server's message if it says no.
- **Charts:** small home-made SVG charts: [lineChart](ajaxos/static/js/ui/charts.js#L65-L101),
  [barChart](ajaxos/static/js/ui/charts.js#L107-L146), [sparkline](ajaxos/static/js/ui/charts.js#L157-L162). Series
  colours are colour-blind safe.
- **Drag and drop:** [sortable](ajaxos/static/js/ui/dnd.js#L16-L87) lets you reorder pinned tools, dashboard widgets
  and table columns with a mouse, finger or keyboard.
- **Downloads:** [downloadFile](ajaxos/static/js/ui/overlay.js#L148-L156) and [toCsv](ajaxos/static/js/ui/overlay.js#L175-L178)
  for exports; [printPage](ajaxos/static/js/ui/overlay.js#L139-L145) for printing.
- **Icons:** drawn from [icons.js](scripts/vendor_icons.py#L39-L62), a copy of the Lucide icon set made by a script so
  nothing is fetched from the internet.

### Looks: colours that mean something

Every colour, size and font is a "token" in [tokens.css](ajaxos/static/css/tokens.css), so changing the Ajax blue in one
place changes it everywhere, and the dark theme simply swaps the tokens. Colours carry meaning across the whole site: red is
critical or overdue, amber is at risk, green is passed. The rest of the styles build up in layers:
[base.css](ajaxos/static/css/base.css), [shell.css](ajaxos/static/css/shell.css), [components.css](ajaxos/static/css/components.css)
and [views.css](ajaxos/static/css/views.css). The full design rules are in [DESIGN.md](docs/DESIGN.md).

[Back to contents](#contents)

## Portfolio and Project Home

### Portfolio: every job on one screen

The Portfolio is the company's front page ([portfolio.js](ajaxos/static/js/views/portfolio.js#L24-L62)). Company
totals sit along the top, then one [card per project](ajaxos/static/js/views/portfolio.js#L65-L89): how far along
it is against the plan, whether it will finish on time, and (if you're allowed to see money) whether it's heading
over budget. Switch to [the table view](ajaxos/static/js/views/portfolio.js#L92-L115) to sort and filter; your
choice is remembered.

The cards come from [list_projects](ajaxos/api/projects.py#L67-L73), which returns only projects you can see,
each built by [project_card](ajaxos/api/projects.py#L30-L64). That function also leaves out the money for roles
without Budget access. The coloured dot is the project's health, drawn by
[healthDot](ajaxos/static/js/shell/shell.js#L253): green on track, amber at risk, red behind. The health
verdict itself comes from [the status report's traffic light](ajaxos/services/status_report.py#L317-L333).

### Project Home: your own dashboard

Each project opens on [Project Home](ajaxos/static/js/views/home.js#L236-L387): a banner saying how the job is doing,
then a grid of **widgets** (small cards like "Next 3 weeks", "Deliveries today", "Cost curve").

- Every widget is described once in [WIDGETS](ajaxos/static/js/views/home.js#L46-L212): its title, icon, which tool
  it needs (so you never see a widget for a tool you can't open), and how it draws itself.
- Each role starts with a sensible layout from [DEFAULTS](ajaxos/static/js/views/home.js#L32-L39). A
  superintendent starts with the look-ahead, weather and deliveries; an executive with the cost curve and budget.
- Press **Customize** to drag widgets around with [sortable](ajaxos/static/js/ui/dnd.js#L16-L87), resize them,
  remove them, or add more from the gallery. The layout is saved as one of your
  [preferences](ajaxos/static/js/core/store.js#L69-L74), so it's yours on every computer.
- A widget added to AjaxOS later is shown to each person once if their role's default has it
  ([INTRODUCED](ajaxos/static/js/views/home.js#L42)); after that it's theirs to keep or remove.

The "Recent activity" widget reads the project's [feed](ajaxos/api/projects.py#L104-L131), which is built from the records
themselves (new RFIs, approved submittals, deliveries...), newest first.

To add a widget: add an entry to `WIDGETS`, and optionally to `DEFAULTS` for the roles that should get it.

[Back to contents](#contents)

## Schedule and Look-Ahead

The schedule is the plan for the job: every task (an **activity**), how long it takes, and which ones must finish
before others can start (the **links**). It comes from Primavera P6 or Outbuild; AjaxOS keeps a copy in the
[Activity](ajaxos/models.py#L183-L210) and [ActivityLink](ajaxos/models.py#L213-L221) tables.

### The Gantt chart

[The Schedule page](ajaxos/static/js/views/schedule.js#L36-L336) draws each activity as a bar from start to finish.

- **Red bars are on the critical path:** they have no spare time (zero float). If one slips, the whole job
  finishes late. The darker part of a bar is the work already done.
- Thin grey bars underneath are the **baseline**, the original plan, so you can see what moved.
- Filters (critical, in progress, next 3 or 6 weeks), zoom (week, month or quarter) and which extras to show are
  remembered for you.
- Click a bar to [open the activity](ajaxos/static/js/views/schedule.js#L214-L299): its dates, float,
  what it waits for and what waits for it, plus the submittals, RFIs, deliveries and inspections tied to it.
  Schedulers can update progress there, which saves through [update_progress](ajaxos/api/schedule.py#L57-L89)
  and recalculates the dates.

The data comes from [get_schedule](ajaxos/api/schedule.py#L29-L46) in one go: activities, links and a summary.

### The critical-path maths (what P6 does when you press F9)

The engine is [cpm.py](ajaxos/services/cpm.py#L133-L223). It works in **working days**: [to_index](ajaxos/services/cpm.py#L33-L37)
numbers every weekday so the maths is plain adding and subtracting.

1. **Put the activities in order** so every activity comes after the ones it waits for
   ([_topological_order](ajaxos/services/cpm.py#L110-L130)). If the links go round in a circle (A waits
   for B waits for A) there's no possible schedule, and AjaxOS says so with a
   [ScheduleLoopError](ajaxos/services/cpm.py#L103-L104) instead of guessing.
2. **Forward pass:** walk from the start, giving each activity the earliest date it can start once everything before it
   is done (finish-to-start, start-to-start, finish-to-finish, plus any lag). Work already started keeps its actual dates.
3. **Backward pass:** walk back from the finish, giving each activity the latest date it can start without delaying the end.
4. **Float** is the gap between the two. Zero float means critical.

The result ([CPMResult](ajaxos/services/cpm.py#L92-L100)) also lists logic problems: activities with no predecessor or
no successor ("open ends") and work that started before what it waits for finished ("out of sequence"). The status
report checks those as rules SCH-1 to SCH-4. [recompute_project](ajaxos/services/cpm.py#L229-L250) loads a
project, runs the engine and saves the dates back; the **Recalculate** button calls it through
[recalculate](ajaxos/api/schedule.py#L92-L104).

### Look-Ahead: the next 3 or 6 weeks

[The Look-Ahead](ajaxos/static/js/views/lookahead.js#L24-L98) is the sheet a superintendent walks the foremen through
every week. Rows are activities happening soon, grouped by company or area; columns are working days. A shaded square
means "that crew should be working on this that day" according to the live schedule, and red squares are critical
work. It's built from the same schedule data, so it's never out of date.

[Back to contents](#contents)

## Submittals and RFIs

### Submittals

A **submittal** is the paperwork (product data, shop drawings, samples) a subcontractor sends to the architect for
approval before buying or building something. Procore tracks *where* each one is. AjaxOS also knows *when* it's
needed, because each submittal points at the schedule activity it feeds (the [Submittal](ajaxos/models.py#L227-L249)
table has an `activity_id`).

[The Submittals page](ajaxos/static/js/views/submittals.js#L30-L158) is the register: filter, group by spec section or
status, and open any item in a [drawer](ajaxos/static/js/views/submittals.js#L88-L126). The drawer shows a
[procurement timeline](ajaxos/static/js/views/submittals.js#L164-L190): submit, design review, fabrication and
delivery, lined up against the install date.

Behind it, [submittal_out](ajaxos/api/pm.py#L31-L48) adds what AjaxOS works out for each submittal:

- **Procurement risk** from [procurement_risk](ajaxos/services/status_report.py#L135-L155): counting back from
  the install date by the lead time and the review time, will the material arrive in time?
- **Overdue to submit:** still with the subcontractor after its "submit by" date.
- **Late from design:** with the architect past the date it was due back.

New submittals get the next number in their spec section ([create_submittal](ajaxos/api/pm.py#L91-L115)).
Edits copy only the allowed fields and are audited ([update_submittal](ajaxos/api/pm.py#L118-L138)).

### RFIs

An **RFI** (Request For Information) is a written question to the design team when the drawings don't answer
something, like "which detail applies at grid C?". [The RFIs page](ajaxos/static/js/views/rfis.js#L24-L143) lists every
RFI with who has it (the "ball in court"), how long it's been open, and what it might cost in money or days. Open one
in its [drawer](ajaxos/static/js/views/rfis.js#L69-L109) to answer or close it.

[rfi_out](ajaxos/api/pm.py#L144-L151) adds days open, whether it's overdue, and the activity it affects (and whether
that activity is critical). Asking an RFI ([create_rfi](ajaxos/api/pm.py#L195-L211)) gives it the next number,
today's date and your name; closing it ([update_rfi](ajaxos/api/pm.py#L214-L232)) fills in the closed date.

Superintendents can ask and answer RFIs as well as project managers: the registry gives both roles write access
(`FIELD_WRITE` in [the registry](ajaxos/registry.py#L61)).

[Back to contents](#contents)

## Submittal & RFI Health

This tool answers one question: **which open submittals and RFIs are going to hold up the work?** Every open item is
lined up against the date the work it feeds needs it, and the ones in trouble go to the top of a risk queue: Critical
first, soonest first, each with the reason.

### What you see

[The page](ajaxos/static/js/views/submittal_health.js#L44-L226) shows a 0-100 **health index**, counts by severity, the
risk queue, and a trend line from saved reviews. Two settings change the maths and are remembered for you:

- **Look-ahead:** how far ahead to look (42 days by default).
- **Review allowance:** how many days the design team gets to review a submittal (14 by default).

["How it's scored"](ajaxos/static/js/views/submittal_health.js#L307-L322) explains each rule in plain words.

### The rules

The engine is [analyze](ajaxos/services/submittal_health.py#L109-L185). For each open item it finds the activity it feeds
and that activity's start (the **need-by date**), then records any problem with [flag](ajaxos/services/submittal_health.py#L117-L127):

| Rule | Severity | Means |
| --- | --- | --- |
| SRH-1 | Data gap | The item has no schedule link or need-by date, so nobody can tell if it's late. |
| SRH-2 | Critical | The need-by date has passed and it still isn't approved or answered. |
| SRH-3 | Critical | The latest safe date to submit (need-by minus lead time minus review) has passed. |
| SRH-4 | At risk | It's with the design team and the review allowance is used up. |
| SRH-5 | At risk | An RFI's response due date has passed. |
| SRH-6 | At risk / Watch | Needed soon (At risk within [NEAR_DAYS](ajaxos/services/submittal_health.py#L44), otherwise Watch). |

"Done" is read loosely from whatever the status says by [submittal_closed](ajaxos/services/submittal_health.py#L87-L92)
and [rfi_closed](ajaxos/services/submittal_health.py#L95-L98), because exports word statuses differently.
The health index is rule HI-1.

### Where the data comes from

The tool reads three lists: the **schedule**, the **submittal log** and the **RFI log**. Each list has two possible
sources, and the **Data** panel on the page shows which one each list is using
([drawSources](ajaxos/static/js/views/submittal_health.js#L149-L171)):

- **Live:** AjaxOS's own records, filled by the connectors: Procore's submittals and RFIs, P6's (or Outbuild's)
  schedule. [rows_from_records](ajaxos/services/submittal_health.py#L191-L205) turns them into plain rows.
- **List:** the project's own copy of that list, kept in AjaxOS ([HealthImport](ajaxos/models.py#L447-L461)). It can
  be filled three ways, and all three end up the same:
  - **a CSV export** uploaded on the page ([import_csv](ajaxos/api/health.py#L201-L214), read by
    [parse_csv](ajaxos/services/submittal_health.py#L284-L302), with [templates](ajaxos/api/health.py#L302-L305) to
    download);
  - **rows sent by another system** as JSON ([put_list](ajaxos/api/health.py#L244-L257)): the door for integrations
    and scripts that already have the data, so nobody has to upload files by hand;
  - **rows typed in** or deleted one at a time in the list editor
    ([listDrawer](ajaxos/static/js/views/submittal_health.js#L272-L304), [add_row](ajaxos/api/health.py#L265-L283),
    [delete_row](ajaxos/api/health.py#L286-L299)).

  Every route checks rows the same way with [clean_rows](ajaxos/services/submittal_health.py#L253-L281): only the
  template's columns, column names matched loosely ("Ball In Court" = ball_in_court), an ID in every row and no ID
  twice. Bad data gets a plain "no" saying what to fix; it's never half-stored. Lists never change the Procore or P6
  records.

**Rule SRH-7** decides the default for each list: **live** when its system is connected (or demo data stands in for
it), otherwise **list** ([default_sources](ajaxos/services/submittal_health.py#L208-L210), using
[live_available](ajaxos/api/health.py#L40-L45)). A person can switch any list either way, and the choice is
remembered for that project ([resolve_sources](ajaxos/api/health.py#L48-L63)). This is how the tool is ready
for the APIs: a job can start today with CSV exports, and as each system is connected its list moves over to live
data on its own, one system at a time, while the rest keep using their lists.

On a live site with nothing connected yet, there are no projects either; an admin can add one by hand
([add_project](ajaxos/api/projects.py#L147-L166), from the "No projects yet" page or the project switcher) and use
this tool on it straight away.

### Saved reviews

[save_snapshot](ajaxos/api/health.py#L135-L158) freezes today's report as a weekly check or the monthly review
(the [HealthSnapshot](ajaxos/models.py#L464-L482) table), so the trend line can compare weeks. Each review
remembers where its lists came from ([source_label](ajaxos/services/submittal_health.py#L213-L220)); saving again
for the same date and the same sources replaces that day's review rather than adding a second one. The report itself is
built by [report](ajaxos/api/health.py#L99-L115).

[Back to contents](#contents)

## Field tools

### Daily Log

[The Daily Log](ajaxos/static/js/views/daily_log.js#L26-L186) is the superintendent's record of one day on site. Pick a
day from the strip along the top (green submitted, amber draft, red missing), then fill in the weather, who was on
site (manpower), notes, safety notes and delays.

Everything another tool already knows is filled in for you. [get_log](ajaxos/api/field.py#L48-L70) adds the day's
deliveries, inspections and the activities the schedule says were in progress, so nobody types the same thing twice.
Saving goes through [save_log](ajaxos/api/field.py#L93-L116); each crew line is a
[ManpowerEntry](ajaxos/models.py#L297-L307). The status report checks that a log was filed every working day
(rule FLD-1).

### Deliveries: the gate board

[The Deliveries page](ajaxos/static/js/views/deliveries.js#L27-L206) is a board: each column a gate, each row an hour the
gate is open, each booked truck a card (green approved, amber needs review, grey arrived).

Booking runs the **Granted delivery rules** (ported from the Granted gate-control app) as you type, through
[check_delivery](ajaxos/api/field.py#L185-L189). The rules are in [evaluate](ajaxos/services/deliveries.py#L57-L137),
with each site's settings in [SiteRules](ajaxos/services/deliveries.py#L20-L32) (48 hours' notice, gate hours, trucks per
slot, maximum pallets). Every rule is checked, so a rejection lists *all* the problems at once. R rules reject; F rules
(F01 early with a reason, F02 an unusually big load, F03 a repeat booking) send the request to review instead:

| Rule | Checks |
| --- | --- |
| R01 | All required information is there: company, material, gate, contact name and a 10-digit phone. |
| R03 | The delivery is for an activity in the six-week look-ahead ([_lookahead](ajaxos/api/field.py#L125-L132)). |
| R05 | At least 48 hours' notice. |
| R06 | The gate is open that day and hour. |
| R07 | The time slot still has room for another truck. |
| R09 | It arrives before the activity it feeds finishes. |
| R10 | It arrives no more than 7 days before install. With a reason it goes to a project admin for review instead (F01). |

[book_delivery](ajaxos/api/field.py#L192-L210) runs the same rules on the server (never trusting the browser's check)
and saves the verdict as the delivery's status. [set_delivery_status](ajaxos/api/field.py#L218-L233) approves,
rejects or marks a truck arrived.

### Inspections

Before work gets covered up (drywall over pipes, concrete over rebar), the city inspector has to sign it off.
[The Inspections page](ajaxos/static/js/views/inspections.js#L23-L141) lists what's coming up and what passed or failed,
each with a one-click link to the jurisdiction's own portal, which is still where the official request is made.

[list_inspections](ajaxos/api/field.py#L284-L298) adds the activity each inspection holds up and the portal link.
[create_inspection](ajaxos/api/field.py#L321-L339) defaults to the building department this job already uses;
[update_inspection](ajaxos/api/field.py#L342-L359) records requests, dates and results.

### AHJ Portals

An **AHJ** ("Authority Having Jurisdiction") is the building department. Each has its own website for requesting
inspections. [The AHJ Portals page](ajaxos/static/js/views/ahj.js#L23-L64) keeps every link in one place instead of
everyone's bookmarks. People who manage inspections can fix a link with [update_ahj](ajaxos/api/field.py#L269-L281),
which only accepts `https://` addresses so nobody can slip in a dangerous link.

[Back to contents](#contents)

## Budget, Change Orders and Billing

These three project tools show money from CMiC. Only roles with Budget access can open them (`MONEY` in
[the registry](ajaxos/registry.py#L62)), and their figures are [hidden from everyone else](#money-is-hidden-from-roles-without-budget).
All three pages are in [financials.js](ajaxos/static/js/views/financials.js).

### Budget

[The Budget page](ajaxos/static/js/views/financials.js#L25-L65) has one row per cost code: what we planned to
spend, what's committed in subcontracts, what's been spent, and what we now expect to spend in total. Red means the
forecast is over budget. [budget](ajaxos/api/financials.py#L22-L34) works out the extra columns from the
[BudgetLine](ajaxos/models.py#L366-L378) figures:

- **Revised budget** = original + approved changes.
- **Variance** = revised − projected (negative means over budget).
- **Uncommitted** = revised − committed.
- **% spent** = cost to date ÷ projected.

### Change Orders

[The Change Orders page](ajaxos/static/js/views/financials.js#L68-L96) lists changes to the owner's contract
(money and days), from [change_orders](ajaxos/api/financials.py#L37-L41). The status report checks the budget still matches the contract plus approved changes (rule FIN-1).

### Billing & Cash

[The Billing & Cash page](ajaxos/static/js/views/financials.js#L99-L146) shows each month-end: billed against earned,
underbilling, and cash position (what the owner has paid us minus what we've paid out). The figures are
[BillingPeriod](ajaxos/models.py#L396-L410) rows, filled from CMiC's month-end export by
[feed_billing](ajaxos/services/cmic_snapshots.py#L99-L116).

Every figure is worked out with the same BGI formulas the company [Underbilling](#underbilling) tool uses, by
[evaluate_job](ajaxos/services/underbilling.py#L84-L111). Click any month and
[showFormulas](ajaxos/static/js/views/financials.js#L149-L159) shows each one with the real numbers filled in, from
[Figure](ajaxos/services/underbilling.py#L61-L69) objects: the rule ID, the formula in words, and the worked sum.

[Back to contents](#contents)

## Underbilling

A job is **underbilled** when it has cost more than we've billed the owner. Ajax is carrying that difference on its own
money, so finance watches it closely. Every month CMiC produces one export, `UNDERBILLING_CASHPOSITION_RPT`, with a row
per job: what the job has cost, what we've billed, what the owner has paid, what we've paid out, and a breakdown by
sub-job. This tool turns that export into the CFO's **Adjusted Underbillings schedule**.

The engine is a rule-for-rule port of BGI's JavaScript engine, with the same rule IDs, so both tools always agree.
It lives in [underbilling_report.py](ajaxos/services/underbilling_report.py).

### Loading a month-end

Finance loads the export as a file ([loadDialog](ajaxos/static/js/views/underbilling.js#L152-L174)) or straight from
BigQuery ([refresh_from_bigquery](ajaxos/api/underbilling.py#L121-L142)). Either way:

1. The file is read: Excel with AjaxOS's own [read_workbook](ajaxos/services/xlsx.py#L55-L133) (no extra library
   needed), or CSV. [records_from_file](ajaxos/services/cmic_snapshots.py#L48-L67) picks the right sheet.
2. Every job is parsed by [parse_records](ajaxos/services/underbilling_report.py#L317-L358) into a
   [Job](ajaxos/services/underbilling_report.py#L175-L218), money turned into cents with [cents](ajaxos/services/underbilling_report.py#L68-L87).
   Rounding copies JavaScript exactly ([_int](ajaxos/services/underbilling_report.py#L361-L367)) so AjaxOS and BGI never differ by a cent.
3. Each job's sub-jobs are read from the `SUBJOB_DETAIL` column by [parse_subjobs](ajaxos/services/underbilling_report.py#L247-L274).
4. [store_export](ajaxos/services/cmic_snapshots.py#L73-L96) keeps it as that month's figures: one
   [CmicExportLoad](ajaxos/models.py#L520-L537) and one [CmicJobRecord](ajaxos/models.py#L540-L551) per job, kept
   *exactly* as CMiC gave it so every rule can be re-run later. Loading a month again replaces it.

### Don't trust the file: re-do every formula

[export_checks](ajaxos/services/underbilling_report.py#L287-L302) re-works every figure instead of trusting CMiC's own
totals, allowing 2 cents for rounding:

- **E1** underbilled = cost to date − billed to date (positive means underbilled). **E2** overbilled is the mirror.
- **E3** cash position = AR paid − AP paid (what the owner paid us minus what we paid out).
- **E4** AP paid = voucher payments + non-voucher payments. **E5** net billed = collected + still owed.
- **E6** the job's row equals the sum of its sub-jobs. **E7** cash position % = cash ÷ contract.
- **P1** cost to date can't be less than AP already paid. **P2** billed can't be more than 105% of the contract.

A job that fails a check is flagged, and the page says which and why. Click any job and its drawer
([showCmicJob](ajaxos/static/js/views/cmic_job.js#L20-L50)) shows [every formula worked out](ajaxos/services/underbilling_report.py#L591-L616)
with the real numbers, plus its AP split by category and its sub-jobs.

### Building the schedule

[schedule_from_exports](ajaxos/services/underbilling_report.py#L472-L502) and
[build_report](ajaxos/services/underbilling_report.py#L510-L564) apply the schedule rules:

- **S1** a job is listed when it's underbilled. **S2** jobs under $10,000 roll into one "small jobs" line.
- **S3** subtotals and the total add up. **S4** jobs are split into "in process" and "not started" (start date after the report date).
- **S5** the change since last month, using last month's stored export, with new and cleared lines marked.
- **S6** each job's share of the total and its rank.

AP is sorted into categories (GCs, GRs, Trades, Insurance...) by the end of each sub-job's name, by
[categorize](ajaxos/services/underbilling_report.py#L156-L169); [ap_by_category](ajaxos/services/underbilling_report.py#L370-L393)
adds them up.

### Checking an issued schedule

If the CFO has already issued a schedule, load it with [issuedDialog](ajaxos/static/js/views/underbilling.js#L177-L193).
[parse_schedule](ajaxos/services/underbilling_report.py#L429-L469) reads it and two more rules compare it with CMiC:
**X0** every job on the schedule is in the export, and **X1** the amounts agree within $1 (the schedule is printed in whole dollars).

### Downloading

[workbook](ajaxos/services/cmic_snapshots.py#L198-L248) builds the Excel download (Schedule, Jobs, AP by category, Data check, About)
with AjaxOS's own [write_workbook](ajaxos/services/xlsx.py#L206-L264). The page itself is
[underbilling.js](ajaxos/static/js/views/underbilling.js#L29-L149); its data comes from [schedule](ajaxos/api/underbilling.py#L60-L81).
Like every CMiC tool, it's behind the [company-email lock](#the-cmic-company-email-lock).

[Back to contents](#contents)

## CMiC Data and My CMiC Jobs

Both pages read the stored CMiC month-end exports (the same ones [Underbilling](#underbilling) uses), and both sit
behind the [company-email lock](#the-cmic-company-email-lock): you must be signed in with an Ajax company email, or have
an admin's say-so. Their routes are in [api/cmic.py](ajaxos/api/cmic.py).

### CMiC Data: every job, sliced any way you like

[The CMiC Data page](ajaxos/static/js/views/cmic_data.js#L54-L217) puts every job from a month-end export in one table and
gives you a dropdown for each way finance and operations usually slice it:

- **Month-end**, and the job's **business unit**, **project executive**, **region**, **area manager**,
  **status** (started or not), **billing position** and **AR status**.
- **Underbilled** band and **contract size** band, worked out by [bands](ajaxos/services/cmic_snapshots.py#L276-L284).
- **Data checks:** every row, only rows failing a check, only clean rows, or one specific rule.
- **Following:** only the jobs you follow, or the ones you don't. **In AjaxOS:** jobs that have an AjaxOS project.
- **Group by**, **Columns** (Billing, Cash & AR & AP, AP by category, or Everything) and **Sort**.

The dropdowns are listed once in [FILTERS](ajaxos/static/js/views/cmic_data.js#L28-L34); [shown](ajaxos/static/js/views/cmic_data.js#L145-L148)
applies them and [apply](ajaxos/static/js/views/cmic_data.js#L151-L165) redraws the totals strip (jobs, contract,
underbilled, overbilled, cash, AP outstanding) for exactly the rows you're looking at. Your filters are remembered.
Star a job to follow it, export what's shown as CSV, or click a job for its drawer with every formula worked out.

Each row is built on the server by [job_rows](ajaxos/services/cmic_snapshots.py#L287-L316): every CMiC figure plus what
AjaxOS works out (change since last month, AP by category, failed checks). [jobs](ajaxos/api/cmic.py#L80-L97) adds the
dropdown choices and marks which jobs you follow and which have an AjaxOS project you can open.

### My CMiC Jobs: just the jobs you care about

[The My CMiC Jobs page](ajaxos/static/js/views/cmic_mine.js#L25-L257) opens on only the jobs you picked (say jobs 7, 34 and
102). Add a job by typing its number or name, remove one with its x, or star jobs on the CMiC Data page. Each job is a
card with how underbilled it is, how that changed since last month (with a small trend line), its cash position and any
failed checks.

- Your list is saved just for you by [save_mine](ajaxos/api/cmic.py#L159-L167), as a preference. Every code is checked
  first by [_clean_codes](ajaxos/api/cmic.py#L62-L74): it must look like a CMiC job code, repeats are dropped, and
  there's a limit of 200.
- [mine](ajaxos/api/cmic.py#L135-L151) returns your jobs with their month-by-month history, any you follow that aren't in this
  month's export, and your saved reports.

### Reports on the jobs you pick

**New report** opens the [report builder](ajaxos/static/js/views/cmic_mine.js#L157-L212). It **starts from your last
report**: the same jobs and the same sections. From there you can add any job, remove jobs, switch to the jobs you
follow, or start empty. Pick the month-end and sections (summary table, every formula per job, AP by category, sub-jobs,
underbilled by month) and build it.

- [create_report](ajaxos/api/cmic.py#L186-L200) saves the report's *choices* (a [CmicReport](ajaxos/models.py#L566-L579)):
  title, month-end, jobs and sections. That saved choice is what the next report starts from.
- The figures are never stored in the report. [report_data](ajaxos/api/cmic.py#L210-L218) rebuilds them from the stored
  CMiC export every time you [open the report](ajaxos/static/js/views/cmic_mine.js#L117-L151), so a report can never
  disagree with CMiC.
- Reports are private: [_own_report](ajaxos/api/cmic.py#L178-L183) treats anyone else's report as if it didn't exist.
- Print a report, or download it as Excel with [report_workbook](ajaxos/api/cmic.py#L238-L283) (sheets for jobs, AP by
  category, sub-jobs and underbilled by month).
- The copy button on a saved report starts a new report from that one instead of the last.

[Back to contents](#contents)

## Status Report

The Project Status Report is one report built from every system: the schedule from P6, submittals, RFIs and logs from
Procore, money from CMiC. Then it fact-checks itself: do the systems agree with each other?

### Building it

Open [the page](ajaxos/static/js/views/status_report.js#L29-L153) and the report is built right then by
[build_report](ajaxos/services/status_report.py#L345-L370), which gathers five summaries:

- [Schedule](ajaxos/services/status_report.py#L46-L109): % complete, forecast finish against the contract date,
  the critical path, float, and what's late.
- [Submittals](ajaxos/services/status_report.py#L112-L132): counts by status, overdue, late from design, average
  review time, and the ones that threaten critical work.
- [RFIs](ajaxos/services/status_report.py#L158-L172): open and overdue counts, average days to answer, cost and
  schedule impacts.
- [Field](ajaxos/services/status_report.py#L175-L199): manpower over the last 30 days, logs filed, deliveries and inspections.
- [Money](ajaxos/services/status_report.py#L202-L242): budget, change orders, billing and cash, with the same
  underbilling formulas as the company tool.

### The fact-check

[run_checks](ajaxos/services/status_report.py#L260-L311) compares the systems. Each check has an ID, says what it tests,
passes or fails with the evidence, and names the systems it compared:

| Check | Tests |
| --- | --- |
| SCH-1 | The schedule logic has no loops. |
| SCH-2 | Every activity is tied in (no open ends). |
| SCH-3 | Progress follows the logic (no out-of-sequence work). |
| SCH-4 | The forecast meets the contract completion date. |
| SUB-1 | Every submittal feeds a schedule activity. |
| SUB-2 | No submittal threatens an install date. |
| FIN-1 | The budget matches the contract including approved changes. |
| FIN-2 | Cost to date never goes backwards. |
| FIN-3 | Billing passes BGI's plausibility rules (P1, P2). |
| X-1 | Money spent tracks work in place (CMiC against P6). |
| FLD-1 | A daily log was submitted every working day. |

The cover page shows a plain traffic light from [health](ajaxos/services/status_report.py#L317-L333), and
[sources_status](ajaxos/services/status_report.py#L336-L342) says when each system last synced.

### Snapshots

"Save snapshot" (or the monthly report) freezes a copy with [take_snapshot](ajaxos/api/reports.py#L55-L69), as a
[ReportSnapshot](ajaxos/models.py#L432-L441), so last month's report never changes after the fact. Everyone reads
the live report and snapshots through [redact](ajaxos/api/reports.py#L26-L39), which removes the money for roles that can't
open Budget.

To add a check: add it to `run_checks()` with an ID and the systems it compares, and add a test.

[Back to contents](#contents)

## Monthly Scorecard

Every month each project owes the region a set of deliverables: the schedule update, the cost review, the submittal and
RFI health report, the client report and so on. [The Monthly Scorecard](ajaxos/static/js/views/scorecard.js#L28-L181) is
that checklist, one per project per month.

### What you see

- **This month:** [the checklist by category](ajaxos/static/js/views/scorecard.js#L60-L80). Tick an item once the
  team has checked it exists, move its due date, or leave a note or link. Each change saves through
  [update_entry](ajaxos/api/scorecard.py#L83-L111), recording who and when.
- **History:** [how past months ended](ajaxos/static/js/views/scorecard.js#L83-L92) for this project.
- **Regional:** [every project side by side](ajaxos/static/js/views/scorecard.js#L95-L107) for the month, from
  [regional](ajaxos/api/scorecard.py#L123-L135), with a CSV export.

### The rules

The items come from [DEFAULT_ITEMS](ajaxos/services/scorecard.py#L31-L52), loaded the first time by
[ensure_items](ajaxos/services/scorecard.py#L55-L60). Executives and admins can add or retire items for everyone
([add_item](ajaxos/api/scorecard.py#L170-L184)).

- **SC-1** [due_date](ajaxos/services/scorecard.py#L69-L72): an item's due date is its day of the month (moved to the
  month's last day if the month is shorter), unless the team set another date.
- **SC-2** [status](ajaxos/services/scorecard.py#L75-L79): Complete when ticked, otherwise Pending, or Overdue once the due
  date has passed.
- **SC-3** [stats](ajaxos/services/scorecard.py#L82-L87): the score is the share of items done.

AjaxOS also looks for **evidence** in its own data that an item was done that month, like a saved health review or a
status-report snapshot ([evidence](ajaxos/services/scorecard.py#L90-L103)). It shows as a hint, but it never ticks an
item for you: a person confirms it.

[Back to contents](#contents)

## Directories

A phone book, with search, that stays in step with Procore.

- **Project Directory** ([renderProject](ajaxos/static/js/views/directory.js#L39-L48)): the Ajax team on the job and
  every company working on it. [directory](ajaxos/api/projects.py#L83-L96) finds the companies from the schedule
  (whoever owns activities) and adds their contacts.
- **Company Directory** ([renderCompany](ajaxos/static/js/views/directory.js#L51-L58)): every subcontractor, supplier
  and design firm, from [companies](ajaxos/api/admin.py#L161-L168).

Click a company for [its drawer](ajaxos/static/js/views/directory.js#L18-L26): kind, trade, phone, email and its
people. The records are [Company](ajaxos/models.py#L118-L127) and [Contact](ajaxos/models.py#L130-L138).

[Back to contents](#contents)

## Talking to other systems

A **connector** is how AjaxOS copies data in from another company's system. Every connector follows the same shape,
[Connector](ajaxos/connectors/base.py#L37-L100), so the rest of AjaxOS never cares which vendor it's talking to. All of
them are listed in one dictionary, [CONNECTORS](ajaxos/connectors/__init__.py#L13-L15).

### What every connector does

- **Say whether it's set up** ([is_configured](ajaxos/connectors/base.py#L48-L50)): are its credentials
  present? Its [mode](ajaxos/connectors/base.py#L52-L57) is then "live", or "demo" (made-up data) or "off".
- **Test the connection** ([test_connection](ajaxos/connectors/base.py#L71-L75)): the cheapest possible
  call to prove the credentials work, without copying anything.
- **Sync a project** ([sync_project](ajaxos/connectors/base.py#L77-L79)): copy one project's records in.
  Records are matched by `(source, source_id)`, so syncing twice updates instead of duplicating.
- [run_sync](ajaxos/connectors/base.py#L83-L100) wraps every sync: it records the attempt as a
  [SyncRun](ajaxos/models.py#L416-L426) and makes sure one failure can never crash the app.

Credentials come only from [the settings](ajaxos/config.py#L83-L171), never from the code.

### The connectors

- **Procore** ([ProcoreConnector](ajaxos/connectors/procore.py#L87-L160)): today it copies submittals and RFIs;
  daily logs and the directory are next. [ProcoreClient](ajaxos/connectors/procore.py#L44-L84) signs in with the app's id and secret, keeps the
  access token fresh, and [pages](ajaxos/connectors/procore.py#L74-L84) through long lists.
- **Primavera P6** ([P6Connector](ajaxos/connectors/p6.py#L39-L107)): activities and links from P6's REST API. After a
  sync it re-runs [the critical-path maths](ajaxos/services/cpm.py#L229-L250) so float and dates are current.
- **Outbuild** ([OutbuildConnector](ajaxos/connectors/outbuild.py#L21-L35)): waiting on API access from Outbuild,
  so it honestly says "not built yet" instead of pretending.
- **CMiC** ([CMiCConnector](ajaxos/connectors/cmic.py#L32-L138)): CMiC's data lives in a Google BigQuery data mart, so
  this reads it through [the read-only BigQuery client](#bigquery-read-only-four-locks-deep). The **CMiC field map**
  ([cmic_mapping.py](ajaxos/connectors/cmic_mapping.py#L91-L126)) says which BigQuery table and column fills each AjaxOS field,
  so nobody hard-codes table names. [read_underbilling_report](ajaxos/connectors/cmic.py#L123-L138)
  reads the month-end underbilling export.

To wire a new connector: implement `sync_project()` in `connectors/<vendor>.py`, match records by `(source, source_id)`,
and call `recompute_project()` after schedule syncs.

### The Integrations page

[renderIntegrations](ajaxos/static/js/views/admin.js#L32-L81) is the fuse box (admins only). Each card says
whether that system is connected, which AjaxOS tools it feeds, which settings it still needs, and its recent sync runs
([integrations](ajaxos/api/admin.py#L28-L36)). **Test** calls [test_integration](ajaxos/api/admin.py#L39-L46);
**Sync now** calls [sync_integration](ajaxos/api/admin.py#L49-L59), which is audited. The BigQuery panel is
explained in the next chapter.

[Back to contents](#contents)

## BigQuery: read-only, four locks deep

Ajax's CMiC data sits in Google BigQuery. AjaxOS must be able to **read** it and must never be able to **change** it. So
there isn't one lock but four, and AjaxOS refuses to read anything until it has checked every one. The plain-English
version for IT is [docs/BIGQUERY.md](docs/BIGQUERY.md); the code is [connectors/bigquery.py](ajaxos/connectors/bigquery.py#L270-L418).

### The locks

1. **The sign-in itself is read-only (BQ-1).** AjaxOS asks Google only for the
   [read-only scope](ajaxos/connectors/bigquery.py#L40), "view your BigQuery data".
   [load_read_only_credentials](ajaxos/connectors/bigquery.py#L185-L223) loads the credentials with only
   that scope, and [_real_client](ajaxos/connectors/bigquery.py#L291-L300) refuses to continue if the
   library ever tries to widen it.
2. **Only a service account (BQ-2).** A robot account, never a person's own sign-in, because a person's account usually
   can change things. [is_service_identity](ajaxos/connectors/bigquery.py#L231-L238) checks.
3. **The account can't change the tables (BQ-3, BQ-4).** AjaxOS asks Google which permissions the account has on each table
   it reads. It must be able to read ([READ_PERMISSIONS](ajaxos/connectors/bigquery.py#L43)) and must have none
   of the [write permissions](ajaxos/connectors/bigquery.py#L44-L52). If it could change anything, AjaxOS refuses
   to use it at all, even though it would never try. [check](ajaxos/connectors/bigquery.py#L317-L347) runs these.
4. **Only one SELECT, capped (BQ-5).** Queries are built by AjaxOS itself with [build_select](ajaxos/connectors/bigquery.py#L121-L130):
   names are checked by [ident](ajaxos/connectors/bigquery.py#L85-L89), values are passed as parameters (never pasted into the
   text), and [assert_select_only](ajaxos/connectors/bigquery.py#L101-L118) refuses anything that isn't a single
   SELECT. Every query has a size cap so a mistake can't run up a bill. **Nobody can type their own SQL** into AjaxOS.

Before every read, [_require_safe](ajaxos/connectors/bigquery.py#L349-L358) makes sure the checks
passed recently (they're redone at least every six hours) and covered the table being read.

### Only five doors

The class has exactly five methods that talk to BigQuery: [tables](ajaxos/connectors/bigquery.py#L362-L371),
[schema](ajaxos/connectors/bigquery.py#L373-L377), [preview](ajaxos/connectors/bigquery.py#L379-L386),
[select](ajaxos/connectors/bigquery.py#L388-L410) and the safety [check](ajaxos/connectors/bigquery.py#L317-L347).
A test reads the code itself and fails if anything else ever touches the BigQuery client.

### For admins

The [BigQuery panel](ajaxos/static/js/views/admin.js#L84-L120) on the Integrations page shows the settings and each
lock's result ([status](ajaxos/api/bigquery.py#L47-L67)). Admins can [browse table names](ajaxos/static/js/views/admin.js#L123-L139)
and [columns](ajaxos/static/js/views/admin.js#L142-L165) (names only) and preview 20 rows, which is audited
([table_preview](ajaxos/api/bigquery.py#L106-L113)). To set up the field map without seeing any data,
[bigquery_schema.py](scripts/bigquery_schema.py#L29-L68) lists table and column names only. Project and dataset names stay out of
the repository.

[Back to contents](#contents)

## Demo data

The repository is public, so it never holds real project data. Instead an empty AjaxOS fills itself with made-up but
realistic data, so every page has something to show and every rule has something to check.

- [seed_demo](ajaxos/services/seed.py#L467-L511) creates demo people (one per role, all with the same demo password),
  companies, building departments and five fictional projects from [PROJECTS](ajaxos/services/seed.py#L154-L165).
- [_seed_project](ajaxos/services/seed.py#L514-L870) builds each project completely: a schedule from a
  [template](ajaxos/services/seed.py#L182-L251) with real critical-path dates, submittals, RFIs, daily logs,
  deliveries, inspections, budget, change orders and billing months, all consistent with each other.
- [demo_cmic.build](ajaxos/services/demo_cmic.py#L86-L144) makes three months of fictional CMiC exports covering the demo
  projects plus made-up jobs, with a few planted errors (E1, E6, P1, P2) so the data checks have something to catch.
- [ensure_demo_guest](ajaxos/services/seed.py#L873-L888) adds an owner's representative from outside the company,
  so you can see the [company-email lock](#the-cmic-company-email-lock) keep them out of CMiC data.

Everything uses a fixed random seed, so the demo is the same every time. The sign-in page lists one demo account per role
([demo_accounts](ajaxos/api/auth.py#L120-L126)) when demo mode is on. Delete `data/ajaxos.db` to start fresh.

The demo people's emails end in `ajax.example` ([DEMO_EMAIL_DOMAIN](ajaxos/config.py#L64)): `.example` is
reserved for examples, so a demo account can never share an address with a real employee. Older demo databases used the
company's real domain; [move_demo_emails](ajaxos/services/seed.py#L64-L75) renames them on start-up.

### Live mode: no demo data

With `AJAXOS_DEMO_MODE=0` AjaxOS is in **live mode**, the way the real site runs. Nothing made-up is ever added:
[lifespan](ajaxos/main.py#L93-L114) skips the demo and instead runs
[ensure_admins](ajaxos/services/accounts.py#L130-L146) (see [first sign-in](#first-sign-in-setup-codes)).

Tools whose outside system isn't connected yet don't show an empty page; they show the same hazard tape as an unbuilt
tool, saying what they're waiting for ("starts working when Procore is connected"). Each tool's
[needs](ajaxos/registry.py#L163-L165) come from its data source (Portfolio needs Procore or CMiC, because that's where
projects come from); [waiting_for](ajaxos/registry.py#L168-L175) checks which of them is connected, and
[tool_status](ajaxos/registry.py#L178-L183) turns that into "live" or "construction". The menus and the server's
guard both ask tool_status, so a waiting tool can't be opened by typing its address either. Tools that run on AjaxOS's
own records (Users, Integrations, AHJ Portals, the CheatSheet, Deliveries, Inspections) work from day one, and so
does [Submittal & RFI Health](#where-the-data-comes-from), which can run on a project's own lists. With no projects yet,
project tools say so instead of opening ([noProjects](ajaxos/static/js/shell/page.js#L56-L59)), and an admin can
add a project by hand ([addProjectDialog](ajaxos/static/js/shell/shell.js#L87-L106)). The Status Report needs at
least one system to cross-check, so it waits too, and Project Home shows a dash with what each figure waits for rather
than zeros that look real ([waits](ajaxos/static/js/views/home.js#L224-L228)).

**The Demo button.** A live site can still offer the demo, safely: the demo runs as a *separate* server with its own
made-up database (on Azure, the `ajaxos-demo` app). The live site's `AJAXOS_DEMO_URL` setting points to it
([demo_link](ajaxos/api/auth.py#L113-L117)), and the sign-in page then shows a **Demo** button that opens the demo site
signed in as its administrator (a link ending `#/login?demo=admin`). Being "admin" there means admin over made-up
projects only; nothing on the demo server can reach the live data.

One more lock, **ACC-6**: demo data only ever goes into a demo database, meaning an empty one or one holding nobody but
demo people ([is_demo_database](ajaxos/services/accounts.py#L149-L155)). So switching demo mode on by mistake
over a live database adds nothing made-up next to real records.

[Back to contents](#contents)

## The browser preview

Some people can't install Python (locked-down company laptops). The browser preview runs the **real** AjaxOS server code
inside a web page, using Pyodide (Python built for browsers). Nothing is installed and no server is needed.

### Building it

[build_preview.py](scripts/build_preview.py#L118-L188) makes a folder, `build/preview/`, that any plain web host can serve:

- Python for the browser and the libraries AjaxOS needs, checked against Pyodide's own checksums. Some hosts won't serve
  .zip files, so each archive is stored unpacked by [unpack_archive](scripts/build_preview.py#L96-L115) and rebuilt
  in the browser.
- AjaxOS's own code as one file, `app.json`, from [app_files](scripts/build_preview.py#L77-L93).
- The normal website files, unchanged, and a version stamp so browsers pick up new builds.

### Starting it

[boot.js](preview/boot.js#L217-L281) runs when the page opens:

1. Load Python, rebuild the library archives ([rebuildArchive](preview/boot.js#L160-L170)) and install them. Files are
   kept in the browser's cache ([cachedFetch](preview/boot.js#L68-L76)), so the second visit starts in seconds.
2. Write AjaxOS's code into Python's in-memory files and start the app with the demo data
   ([start](preview/bridge.py#L100-L110)). The database is saved in the browser, so changes survive a reload.
3. Load the normal website. Its requests are handed straight to the Python app by [request](preview/bridge.py#L113-L157)
   instead of going over the network.

If something goes wrong (a blocked file, a stuck download), [fail](preview/boot.js#L35-L43) shows a clear message instead of
a progress bar that never moves.

Because the same code runs in both places, the backend must stay "Pyodide-friendly": no threads, and no libraries that
only work on a normal computer.

[Back to contents](#contents)

## This CheatSheet

### Writing it

Each chapter is a plain text (Markdown) file in `docs/cheatsheet/`, numbered so they come out in order. A chapter starts
with `## Title`, and may say which AjaxOS pages open it with a hidden line like `<!-- tools: submittals, rfis -->`.

To link words to code, write the link with an `@` and the *name* of the code, not a line number:

```
the [gate](ajaxos/registry.py#L218-L232) checks your email
the whole [settings file](ajaxos/config.py)
a method: [save](ajaxos/static/js/ui/table.js#L51-L53)
a line containing some text: [the CSP](@ajaxos/main.py:"CSP =")
another heading: [Underbilling](#underbilling)
```

Line numbers change every time someone edits a file; names don't. That's what keeps the links right.

### Building it

[The builder](scripts/cheatsheet.py#L592-L669) reads every chapter and:

- finds each named piece of code and works out its lines today ([resolve](scripts/cheatsheet.py#L376-L405)). Python
  is read properly with its own parser ([python_symbols](scripts/cheatsheet.py#L87-L131)); JavaScript is read by
  counting brackets while skipping text in quotes ([js_block_end](scripts/cheatsheet.py#L144-L235));
- writes `CheatSheet.md` for GitHub, where each link becomes `path#L10-L20`, with a table of contents and "back to
  contents" links;
- writes `ajaxos/static/cheatsheet.json` for the page inside AjaxOS;
- lists [every file](#every-file) from the comment at its top, and [every function](#every-function) from the explanation
  written right above it in the code.

Run `python scripts/cheatsheet.py` after any change. `--missing` lists functions nobody has explained yet.

### Keeping it honest

[The CheatSheet test](tests/test_cheatsheet.py) fails when:

- the built files are out of date (someone changed code but didn't rebuild);
- a link points at code that no longer exists, or a heading that isn't there;
- any function, method or class has no explanation comment;
- a live tool has no chapter.

### Reading it beside the code

The two-tabs problem is solved by [the CheatSheet page](ajaxos/static/js/views/cheatsheet.js#L168-L471): the explanation on
the left, the code on the right.

- Click any word with the code mark and [showCode](ajaxos/static/js/views/cheatsheet.js#L234-L281) opens that file with
  the lines lit up and the function's own explanation on top. Website files are read directly; other files come from the
  guarded [code viewer](ajaxos/api/cheatsheet.py#L45-L53), which only hands out files on
  [its fixed list](ajaxos/api/cheatsheet.py#L33-L42), matched exactly.
- The arrows (or `[` and `]`) [step](ajaxos/static/js/views/cheatsheet.js#L306-L313) through every code link in order. "Walk
  through its code" on a heading starts at that section's first link.
- Code is coloured by [colour](ajaxos/static/js/views/cheatsheet.js#L133-L160), with comments stand out because they're the
  plain-English notes.
- The contents follow your reading, search covers headings and every function, and the address always says where you are,
  so you can share a link to an exact explanation and code view.
- The book button on every page header ([howItWorks](ajaxos/static/js/shell/page.js#L39-L42)) opens that page's chapter.

[Back to contents](#contents)

## Tests, scripts and shipping

### Tests

Every change runs the automatic tests (`python -m pytest`). They run offline against a throw-away demo database
([conftest.py](tests/conftest.py)), and each business rule has at least one. A few worth knowing:

- [test_api.py](tests/test_api.py): sign-in is required, the safety header is required, every live tool answers, a viewer
  can't change anything or see money, and the full life of an RFI.
- [test_cmic_access.py](tests/test_cmic_access.py): the company-email lock, including look-alike domains, admin
  overrides, menus and routes agreeing, and private reports.
- [test_bigquery.py](tests/test_bigquery.py): every read-only lock, and that only the five read methods ever touch the client.
- [test_underbilling_report.py](tests/test_underbilling_report.py): the BGI rules give BGI's answers on BGI's own example.
- [test_cpm.py](tests/test_cpm.py) and [test_rules.py](tests/test_rules.py): the schedule maths and the delivery rules.
- [test_cheatsheet.py](tests/test_cheatsheet.py): this CheatSheet is complete and up to date.

### Shipping a change

Work happens on a branch, then a pull request, then the tests must pass, then it's merged. The
[CI workflow](.github/workflows/ci.yml) runs the tests on GitHub for every pull request. IT deploys the server as a container
from the [Dockerfile](Dockerfile) (see [DEPLOY.md](docs/DEPLOY.md)).

### The demo site on Azure

The [deploy workflow](.github/workflows/azure.yml) runs after every change to main: it runs the tests, packs AjaxOS into a
container image (the same [Dockerfile](Dockerfile) IT would use) and, once Azure is connected, puts it live on Azure
Container Apps with [provision.sh](deploy/azure/provision.sh). The first time, that script builds everything the app needs:
a storage share for the database, the Container Apps environment and the app itself from
[containerapp.yaml](deploy/azure/containerapp.yaml). After that it only swaps in the new image.

GitHub signs in to Azure as a "robot" identity made once by [setup-access.sh](deploy/azure/setup-access.sh). There is no
password: GitHub proves the request comes from the main branch of this repository, and the robot may only touch the AjaxOS
resource group. The database is a file on a network share, which can't do the fast "write-ahead" journal, so the app is told to
use the plain one through the [sqlite_journal setting](ajaxos/config.py#L45-L51). The step-by-step guide is in
[DEPLOY.md](docs/DEPLOY.md).

Two more one-time scripts, run in Azure Cloud Shell:

- [go-live.sh](deploy/azure/go-live.sh) switches the site to [live mode](#live-mode-no-demo-data): demo mode off, a
  fresh database file, the given emails as administrators, and a one-time setup code stored only as an Azure secret.
- [spend-cap.sh](deploy/azure/spend-cap.sh) keeps the monthly bill under a limit. Azure budgets only send emails, so
  it adds an off switch: at 80% of the budget a small Logic App stops the app (a stopped app costs nothing), and
  another starts it again on the 1st of the month. While the app is stopped, provision.sh skips deploying rather than
  waking it up.

### Helper scripts

- [build_preview.py](scripts/build_preview.py#L118-L188) builds the [browser preview](#the-browser-preview).
- [cheatsheet.py](scripts/cheatsheet.py#L681-L709) builds [this CheatSheet](#this-cheatsheet).
- [vendor_icons.py](scripts/vendor_icons.py#L39-L62) copies the icons AjaxOS uses into the website.
- [bigquery_schema.py](scripts/bigquery_schema.py#L29-L68) lists BigQuery table and column names for the CMiC field map.

[Back to contents](#contents)

## Tools on the way

Every tool AjaxOS will have is already in [the registry](ajaxos/registry.py#L64-L152), even before it's built. Unbuilt
tools are marked `status="construction"`. They show up in the Tools menu so people can see what's coming, and opening one
shows a popup with yellow-and-black hazard tape: **Under Construction, Not Yet Implemented**, with what the tool will do
and where its data will come from.

- Any button anywhere can open that popup by carrying `data-uc="Feature name"`. One listener for the whole site, in
  [boot](ajaxos/static/js/app.js#L58-L83), catches the click and calls [underConstruction](ajaxos/static/js/ui/overlay.js#L63-L77).
- Opening an unbuilt tool by link shows the same message as a full page ([construction.js](ajaxos/static/js/views/construction.js#L16-L33)),
  so a shared link to a future tool still explains itself.

Planned tools include Documents, Drawings, Specifications, Photos, Meetings, Punch List, Safety, Timesheets, Schedule Health
(the DCMA 14-point checks), Commitments, Invoicing and the Submittal Pre-Review from the Ajax Submittal Manager. The order
is in [ROADMAP.md](docs/ROADMAP.md).

To open a new tool: add its routes in `api/` with guards, add `static/js/views/<tool>.js` with a `render(ctx)`, map it in
[VIEWS](ajaxos/static/js/app.js#L22-L47), flip its status to "live" in the registry, add tests, and write its chapter here.

[Back to contents](#contents)

## Every business rule by ID

Every rule AjaxOS applies has an ID and a test. If a number looks wrong, find its rule here and click through to the code.

| IDs | What they cover | Where |
| --- | --- | --- |
| E1-E7 | Underbilling formulas, re-worked from CMiC's own figures | [export_checks](ajaxos/services/underbilling_report.py#L287-L302), [evaluate_job](ajaxos/services/underbilling.py#L84-L111) |
| P1-P2 | Can the figure even be right? (cost vs AP paid, billed vs contract) | [export_checks](ajaxos/services/underbilling_report.py#L287-L302) |
| S1-S6 | Building the month-end underbilling schedule | [schedule_from_exports](ajaxos/services/underbilling_report.py#L472-L502), [build_report](ajaxos/services/underbilling_report.py#L510-L564) |
| X0-X1 | An issued schedule against CMiC | [build_report](ajaxos/services/underbilling_report.py#L510-L564) |
| R01-R10 | Delivery booking (Granted) | [evaluate](ajaxos/services/deliveries.py#L57-L137) |
| SRH-1 to SRH-6, HI-1 | Submittal & RFI health | [analyze](ajaxos/services/submittal_health.py#L109-L185) |
| SC-1 to SC-3 | Monthly scorecard due dates, status, score | [due_date](ajaxos/services/scorecard.py#L69-L72), [status](ajaxos/services/scorecard.py#L75-L79), [stats](ajaxos/services/scorecard.py#L82-L87) |
| SCH, SUB, FIN, X-1, FLD | The status report's fact-check | [run_checks](ajaxos/services/status_report.py#L260-L311) |
| BQ-1 to BQ-5 | BigQuery read-only locks | [check](ajaxos/connectors/bigquery.py#L317-L347) |
| CPM | Critical path: forward and backward pass, float | [compute](ajaxos/services/cpm.py#L133-L223) |

The BGI rules (E, P, S, X) mirror BGI's own rules document word for word, and the delivery rules mirror Granted's business
rules, so the tools always agree.

[Back to contents](#contents)

## Words you'll see

### Construction and finance

- **Activity:** one task on the schedule, like "Pour level 3 slab".
- **AHJ:** Authority Having Jurisdiction, the building department that inspects work.
- **AP / AR:** Accounts Payable (what we owe subcontractors and suppliers) and Accounts Receivable (what the owner owes us).
- **Ball in court:** who has to act next on a submittal or RFI.
- **Baseline:** the original plan, kept so you can see what moved.
- **Cash position:** what the owner has paid us minus what we've paid out on a job.
- **Change order:** an agreed change to the owner's contract, in money and/or days.
- **Cost code:** a line of the budget, like "Concrete" or "Drywall".
- **Critical path:** the chain of activities with no spare time; if one slips, the finish date slips.
- **Float:** how many working days an activity can slip before it delays the finish.
- **Look-ahead:** the next few weeks of work, for planning crews and deliveries.
- **PX:** Project Executive.
- **RFI:** Request For Information, a written question to the design team.
- **Submittal:** paperwork a subcontractor sends for approval before buying or building something.
- **Underbilled / overbilled:** cost more than we've billed (we're carrying it) / billed more than we've spent.

### Software

- **API and route:** the questions the website may ask the server, each at its own address.
- **Audit trail:** the permanent record of who changed what.
- **Connector:** the code that talks to another company's system.
- **Cookie and session:** how the server remembers you're signed in between requests.
- **Escaping:** turning special characters like `<` into harmless text so typed words can never run as code.
- **Guard:** the check that runs before a route to make sure you're allowed.
- **Preference:** a choice the website remembers for you (layout, columns, theme).
- **Pyodide:** Python built to run inside a web browser.
- **Registry:** the one list of every tool and who may use it.

[Back to contents](#contents)

## Every file

What each file is for, in its own words (the comment at the top of the file).

| File | What it's for |
| --- | --- |
| [.env.example](.env.example) | Copy this file to .env (next to README.md) and fill in what you need. .env is git-ignored. NEVER commit real credentials - this repository is public. |
| [.github/workflows/azure.yml](.github/workflows/azure.yml) | Ship AjaxOS to Azure Container Apps after every change to main. when main changes, GitHub (1) runs the tests, (2) packs AjaxOS into a container image and stores it in GitHub's own registry (ghcr.io, public like the repo, so Azure can fetch it without a password), then (3) signs in to Azure as the robot identity made by deploy/azure/setup-access.sh - no stored password, GitHub proves who it is with a signed token - and runs deploy/azure/provision.sh to put the new image live. Step 3 only runs once the repository variable AZURE_DEPLOY is "on" and the three AZURE_* secrets are set. |
| [CLAUDE.md](CLAUDE.md) | Read this before changing anything. Several people (and several Claude sessions) work in this repo at once; these rules keep the code readable and the pieces fitting together. Product overview: README.md. How it fits together: docs/ARCHITECTURE.md. Look and feel: docs/DESIGN.md. What's next: docs/ROADMAP.md. |
| [Dockerfile](Dockerfile) | AjaxOS server image - for Azure App Service, Azure Container Apps, or any Docker host. ELI5: a sealed box with Python and AjaxOS inside. IT runs the box; nobody installs Python. docker build -t ajaxos . docker run -p 8000:8000 -e AJAXOS_SECRET_KEY=change-me ajaxos |
| [README.md](README.md) | **One website for every Ajax Building Company project.** Schedule (Primavera P6 / Outbuild), submittals and RFIs (Procore), daily logs, deliveries, AHJ inspections and job cost (CMiC) in one place - cross-checked against each other, fast, and arranged the way each person wants. |
| [ajaxos/__init__.py](ajaxos/__init__.py) | AjaxOS - one website for every Ajax Building Company project. |
| [ajaxos/__main__.py](ajaxos/__main__.py) | `python -m ajaxos` starts the website. |
| [ajaxos/api/admin.py](ajaxos/api/admin.py) | Admin routes: integrations (connector status, test, sync), users & roles, company directory. |
| [ajaxos/api/auth.py](ajaxos/api/auth.py) | Sign in, sign out, first-time password setup, and "who am I?". |
| [ajaxos/api/bigquery.py](ajaxos/api/bigquery.py) | Admin routes for the BigQuery (CMiC data mart) connection: status, read-only checks, schema browser. |
| [ajaxos/api/cheatsheet.py](ajaxos/api/cheatsheet.py) | The CheatSheet's code viewer: hands the CheatSheet page the text of AjaxOS's own source files. |
| [ajaxos/api/cmic.py](ajaxos/api/cmic.py) | CMiC Data and My CMiC Jobs: every CMiC job's month-end figures, your own job list, and your reports. |
| [ajaxos/api/common.py](ajaxos/api/common.py) | Small helpers shared by every API module. |
| [ajaxos/api/field.py](ajaxos/api/field.py) | Field routes: Daily Logs, Deliveries and Inspections - the superintendent's day. |
| [ajaxos/api/financials.py](ajaxos/api/financials.py) | Money routes: budget, change orders, and billing & cash (the company underbilling schedule is api/underbilling.py). |
| [ajaxos/api/health.py](ajaxos/api/health.py) | Submittal & RFI health routes: the live exception report, saved reviews, and the project's own lists. |
| [ajaxos/api/meta.py](ajaxos/api/meta.py) | App-wide information: the tool list, roles, preferences, notifications and search. |
| [ajaxos/api/pm.py](ajaxos/api/pm.py) | Project-management routes: Submittals and RFIs (Procore's two busiest tools). |
| [ajaxos/api/projects.py](ajaxos/api/projects.py) | Projects: the portfolio list, one project's details, its team, and its activity feed. |
| [ajaxos/api/reports.py](ajaxos/api/reports.py) | Status Report routes: build one live, or freeze a snapshot for the record. |
| [ajaxos/api/schedule.py](ajaxos/api/schedule.py) | Schedule routes: the Gantt data, progress updates, and recalculation (F9). |
| [ajaxos/api/scorecard.py](ajaxos/api/scorecard.py) | Monthly scorecard routes: one project's checklist, its history, and the regional view. |
| [ajaxos/api/underbilling.py](ajaxos/api/underbilling.py) | Company underbilling routes: the month-end schedule, one job's figures, and loading CMiC's export. |
| [ajaxos/config.py](ajaxos/config.py) | Settings: every knob AjaxOS reads from the outside world lives here. |
| [ajaxos/connectors/__init__.py](ajaxos/connectors/__init__.py) | All connectors, in one dictionary, so the rest of the app can say `CONNECTORS["procore"]`. |
| [ajaxos/connectors/base.py](ajaxos/connectors/base.py) | What every connector (Procore, P6, Outbuild, CMiC) must be able to do. |
| [ajaxos/connectors/bigquery.py](ajaxos/connectors/bigquery.py) | Google BigQuery, read-only: how AjaxOS reads Ajax's CMiC data mart without being able to change it. |
| [ajaxos/connectors/cmic.py](ajaxos/connectors/cmic.py) | CMiC connector: job cost, change orders and month-end billing/cash, read from Ajax's BigQuery data mart. |
| [ajaxos/connectors/cmic_mapping.py](ajaxos/connectors/cmic_mapping.py) | The CMiC field map: which BigQuery column fills which AjaxOS field. |
| [ajaxos/connectors/outbuild.py](ajaxos/connectors/outbuild.py) | Outbuild connector (placeholder). |
| [ajaxos/connectors/p6.py](ajaxos/connectors/p6.py) | Primavera P6 EPPM connector: activities, relationships and dates. |
| [ajaxos/connectors/procore.py](ajaxos/connectors/procore.py) | Procore connector: submittals, RFIs, daily logs and the directory. |
| [ajaxos/db.py](ajaxos/db.py) | Database plumbing: open the database, create the tables, hand out sessions. |
| [ajaxos/main.py](ajaxos/main.py) | The web server: wires every piece together and serves the website. |
| [ajaxos/models.py](ajaxos/models.py) | The AjaxOS data model: one tidy, shared shape for every piece of project information. |
| [ajaxos/registry.py](ajaxos/registry.py) | The tool registry: the one list of every tool AjaxOS has (or will have), and who may use it. |
| [ajaxos/security.py](ajaxos/security.py) | Sign-in and permissions. |
| [ajaxos/services/accounts.py](ajaxos/services/accounts.py) | Accounts: how real people get into a live AjaxOS (no demo data), and the rules that keep that safe. |
| [ajaxos/services/cmic_snapshots.py](ajaxos/services/cmic_snapshots.py) | CMiC month-end exports: load them, keep one per month, and build the underbilling report from them. |
| [ajaxos/services/cpm.py](ajaxos/services/cpm.py) | Critical Path Method (CPM) engine - the math P6 does when you press F9. |
| [ajaxos/services/deliveries.py](ajaxos/services/deliveries.py) | Delivery booking rules, ported from the Granted gate-control app. |
| [ajaxos/services/demo_cmic.py](ajaxos/services/demo_cmic.py) | Demo CMiC month-end exports: three months of a made-up company-wide UNDERBILLING_CASHPOSITION report. |
| [ajaxos/services/scorecard.py](ajaxos/services/scorecard.py) | Monthly deliverables scorecard: did each project turn in its monthly reports on time? |
| [ajaxos/services/seed.py](ajaxos/services/seed.py) | Demo data: five made-up Ajax projects with everything filled in. |
| [ajaxos/services/status_report.py](ajaxos/services/status_report.py) | The Project Status Report: one snapshot built from every system, with its own fact-check. |
| [ajaxos/services/submittal_health.py](ajaxos/services/submittal_health.py) | Submittal & RFI health: which open submittals and RFIs threaten the work they feed. |
| [ajaxos/services/underbilling.py](ajaxos/services/underbilling.py) | Underbilling and cash-position rules for ONE project's month-ends (the Billing & Cash page). |
| [ajaxos/services/underbilling_report.py](ajaxos/services/underbilling_report.py) | The company underbilling report: the BGI engine, rule for rule, on CMiC's month-end export. |
| [ajaxos/services/xlsx.py](ajaxos/services/xlsx.py) | Read and write Excel .xlsx files with nothing but the Python standard library. |
| [ajaxos/static/css/base.css](ajaxos/static/css/base.css) | Base: page reset, typography, and the small building blocks used everywhere (buttons, inputs, pills, panels, tabs, tooltips). |
| [ajaxos/static/css/components.css](ajaxos/static/css/components.css) | Components: menus, modals, drawers, toasts, the data table, the command palette - and the hazard-tape "Under Construction" popup. |
| [ajaxos/static/css/shell.css](ajaxos/static/css/shell.css) | Shell: the frame around every page - top bar, left rail, page header - plus the sign-in screen. |
| [ajaxos/static/css/tokens.css](ajaxos/static/css/tokens.css) | Design tokens: every colour, font, size and timing the site uses, in one place. instead of typing "#0133A2" in fifty places, everything says var(--ajax). Change it here and the whole site follows. The dark theme is the same list with different values (see [data-theme="dark"] below). |
| [ajaxos/static/css/views.css](ajaxos/static/css/views.css) | Views: styles that belong to one page (portfolio cards, dashboard widgets, the Gantt chart, the deliveries board, the daily log, the status report), plus the shared chart styles. |
| [ajaxos/static/index.html](ajaxos/static/index.html) | AjaxOS - the single page every screen is drawn into. ELI5: this file only loads the styles and starts js/app.js; app.js does the rest. |
| [ajaxos/static/js/app.js](ajaxos/static/js/app.js) | app.js - the starting point of the website. when the page opens, this file 1. asks the server "is anyone signed in?" - if not, shows the sign-in page; 2. loads the user's tools, projects and preferences; 3. draws the shell (top bar + rail); 4. listens to the address bar and loads the right page module each time it changes. Page modules live in /static/js/views/ and are only downloaded the first time they're needed, so the site starts fast. |
| [ajaxos/static/js/core/api.js](ajaxos/static/js/core/api.js) | API client: the one place the website talks to the server. every page calls api.get('/api/projects') instead of fetch(...) directly. That way the "please sign in again" handling, the safety header and the error messages are written once, here. |
| [ajaxos/static/js/core/dom.js](ajaxos/static/js/core/dom.js) | DOM helpers: build HTML safely, find elements, format numbers and dates. `html` is how every page writes its HTML. Anything you drop into it with ${...} is automatically made safe ("escaped"), so text from a database - say an RFI subject containing "<script>" - shows up as plain text and can never run. To insert HTML you built yourself (like an icon), wrap it in raw(...). |
| [ajaxos/static/js/core/router.js](ajaxos/static/js/core/router.js) | Router: turns the address after "#" into "which page to show". the whole website is one HTML page. When you click a link like #/p/1/submittals, nothing is downloaded - the router reads the address and asks the right page module to draw itself. Back/forward buttons work for free. |
| [ajaxos/static/js/core/store.js](ajaxos/static/js/core/store.js) | Store: what the website remembers while it's open. a shared notebook every page can read - who's signed in, which tools they can use, the project list, and their saved preferences. Preferences are saved to the server (so they follow you to another computer) a moment after you change them, and kept in the browser too so pages load instantly. |
| [ajaxos/static/js/shell/page.js](ajaxos/static/js/shell/page.js) | Page building blocks every tool page shares: the header (breadcrumbs, title, data-source tag, action buttons), tabs, loading and error states. so every page looks and behaves the same, pages call pageHead({...}) instead of writing their own header HTML. |
| [ajaxos/static/js/shell/shell.js](ajaxos/static/js/shell/shell.js) | The shell: the frame that stays put while pages change. the top bar is how you jump anywhere (project, tool, search). The rail on the left is YOUR shortcut list - star tools in the Tools menu to pin them, drag them into any order, collapse the rail for more room. All of it is remembered. |
| [ajaxos/static/js/theme-boot.js](ajaxos/static/js/theme-boot.js) | Runs before anything is drawn so a dark-theme user never sees a white flash. (Their saved theme is copied into the browser by store.js -> applyLookPrefs.) |
| [ajaxos/static/js/ui/charts.js](ajaxos/static/js/ui/charts.js) | Charts: small, dependency-free SVG charts (line, bar, segmented bar, sparkline). give a chart some labels and numbers and it draws itself to fit its box, redraws when the box is resized, and shows exact values when you hover. |
| [ajaxos/static/js/ui/dnd.js](ajaxos/static/js/ui/dnd.js) | Drag-and-drop reordering for lists and grids (pinned tools, dashboard widgets, table columns). press on an item and move the mouse a few pixels - a floating copy follows your pointer while the real item turns into a dashed "drop here" outline that jumps to wherever you're pointing. Let go and the list keeps the new order; `onEnd` receives the new list of ids so the caller can save it. Works with mouse, pen and touch (Pointer Events), and in any layout. |
| [ajaxos/static/js/ui/form.js](ajaxos/static/js/ui/form.js) | Forms in a dialog, described as data. instead of hand-writing HTML for every "Create RFI" / "Book delivery" form, a page lists its fields and formModal() draws them, collects the answers, checks required ones, and calls onSubmit(values). If onSubmit throws (e.g. the server said no), the message is shown in the dialog and it stays open. |
| [ajaxos/static/js/ui/overlay.js](ajaxos/static/js/ui/overlay.js) | Overlays: modals, the Under Construction popup, side drawers, toasts and dropdown popovers. Everything that floats above the page lives here. openModal({...}) a centred dialog box (forms, confirmations) underConstruction(name) the hazard-tape "not built yet" box openDrawer({...}) a panel that slides in from the right to show details toast('Saved') a little message at the bottom that fades away popover(button, fn) a dropdown menu anchored under a button |
| [ajaxos/static/js/ui/table.js](ajaxos/static/js/ui/table.js) | DataTable: the sortable, searchable, filterable, customizable table used by every register (submittals, RFIs, budget, deliveries...). you hand it a list of rows and a description of the columns. It draws a table with a search box, "Filters", "Group by" and "Columns" buttons. People can click headers to sort, hide or drag columns into their own order, and group rows - and those choices are remembered per person (saved under "table:<id>" in their preferences). |
| [ajaxos/static/js/views/admin.js](ajaxos/static/js/views/admin.js) | Admin: Integrations (the connections to Procore, P6, Outbuild and CMiC) and Users & Permissions (who can open which tool). Integrations is the fuse box - each card says whether that system is connected, which AjaxOS tools it feeds, and which settings it still needs. "Test" checks the credentials; "Sync now" pulls a project's records in. Users & Permissions shows every person's role and a grid of what each role can do in each tool (none / read / write / admin). "Add person" creates an account with no password and shows a one-time setup code to hand over; the person chooses their own password with it on the sign-in page. "New code" does the same for someone who forgot theirs (their old password stops working). |
| [ajaxos/static/js/views/ahj.js](ajaxos/static/js/views/ahj.js) | AHJ Portals: every building department Ajax works with, and the link to its online inspection portal. each city or county has its own website for requesting inspections. Instead of everyone keeping bookmarks, the links live here (and on each project's Inspections page). People with inspection rights can add a building department or fix a link. |
| [ajaxos/static/js/views/cheatsheet.js](ajaxos/static/js/views/cheatsheet.js) | CheatSheet: every part of AjaxOS explained in plain words, with the code it talks about open right beside the explanation. a book on the left, the machine it describes on the right. The left side is the CheatSheet (written in docs/cheatsheet/, built by scripts/cheatsheet.py into static/cheatsheet.json - the same text as CheatSheet.md on GitHub). Underlined words with a </> mark are links to code: click one and the right side opens that file with those exact lines lit up, plus the function's own one-line explanation on top. "Next" and "Previous" walk through every code link in order, so you can read a whole chapter while the code follows along - no second tab. |
| [ajaxos/static/js/views/cmic_data.js](ajaxos/static/js/views/cmic_data.js) | CMiC Data: every CMiC job's month-end figures, sliced any way you like. CMiC's month-end export lists every job in the company. This page puts all of it in one table and gives you a dropdown for every way finance and operations usually slice it: month-end, business unit, project executive, region, area manager, status, billing position, how underbilled, contract size, AR status, failed data checks, jobs you follow, jobs linked to AjaxOS - plus "group by", column sets and sorting. The numbers at the top add up only the rows you're looking at. Click a job for every formula worked out. Only people signed in with a company email can open it (registry "cmic" gate). Your filters are remembered (preference "cmic-data:view"). |
| [ajaxos/static/js/views/cmic_job.js](ajaxos/static/js/views/cmic_job.js) | One CMiC job, explained: the drawer that opens when you click a job on the Underbilling, CMiC Data or My CMiC Jobs pages. shows the job's month-end figures the way CMiC reported them, then works every formula out with the real numbers (E1 underbilled = cost − billed, and so on) and says when CMiC's own figure disagrees. Below that: what the job has paid out, split by category (GCs, GRs, Trades, Insurance...), and every sub-job. The server side is services/cmic_snapshots.py:job_detail. |
| [ajaxos/static/js/views/cmic_mine.js](ajaxos/static/js/views/cmic_mine.js) | My CMiC Jobs: the CMiC jobs you follow, and reports on the jobs you pick. out of every job in CMiC, pick the handful you care about (say jobs 7, 34 and 102). They're saved for you, so this page always opens on just those: how underbilled each is, how that changed, cash, and any failed data checks. "New report" builds a report on any jobs you choose - add some, remove some - and the next report starts from the jobs and sections of your last one. Reports are yours only, rebuilt from the stored CMiC export each time you open one, and can be printed or downloaded as Excel. Company emails only. |
| [ajaxos/static/js/views/construction.js](ajaxos/static/js/views/construction.js) | The page shown when someone opens (by link) a tool that isn't turned on: either it isn't built yet, or (on a live site) the system it needs isn't connected yet, e.g. "starts working when Procore is connected". From menus they get the hazard-tape popup instead; this is the same idea as a full page, so a shared link to a future tool still explains itself. |
| [ajaxos/static/js/views/daily_log.js](ajaxos/static/js/views/daily_log.js) | Daily Log: the superintendent's record of one day on site. pick a day from the strip along the top (green = submitted, amber = draft, red = missing). Type in the weather, who was on site (manpower), and notes. Everything another tool already knows - which activities were in progress, which trucks arrived, which inspections happened - is filled in on the right automatically, so nobody types it twice. "Copy crews from previous day" saves re-typing the same companies every morning. |
| [ajaxos/static/js/views/deliveries.js](ajaxos/static/js/views/deliveries.js) | Deliveries: the gate board, with the Granted booking rules built in. each column is a gate, each row an hour the gate is open. Every booked truck is a card in its slot (green = approved, amber = needs review, grey = arrived). Book a delivery and the form checks the rules AS YOU TYPE - 48 hours' notice, gate open that day, room in the slot, material for upcoming work - and tells you exactly what's wrong and how to fix it before you submit. |
| [ajaxos/static/js/views/directory.js](ajaxos/static/js/views/directory.js) | Directory: who's who. The project directory lists the team and every company working on the job; the company directory lists every firm Ajax works with. a phone book, with search, that's always in step with Procore. |
| [ajaxos/static/js/views/financials.js](ajaxos/static/js/views/financials.js) | Financials (from CMiC): Budget, Change Orders, and Billing & Cash. - Budget: every cost code - what we planned to spend, what we've committed in subcontracts, what we've spent, and what we now expect to spend in total. Red means the forecast is over budget. - Change Orders: changes to the owner's contract (money and days). - Billing & Cash: month by month, have we billed the owner for what we've spent? Click any month to see the BGI formulas worked out with real numbers. |
| [ajaxos/static/js/views/home.js](ajaxos/static/js/views/home.js) | Project Home: a dashboard of "widgets" each person arranges for themselves. the top banner says which job you're on and how it's doing. Below it are widgets - small cards like "Next 3 weeks", "Deliveries today", "Cost curve". Press Customize to drag them around, change their size, remove them, or add others from the gallery. Your layout is saved to your account, and each role starts with a sensible default (a superintendent sees field widgets first, an executive sees money first). |
| [ajaxos/static/js/views/inspections.js](ajaxos/static/js/views/inspections.js) | Inspections: requests to the building department (AHJ) and their results. before work gets covered up (drywall over pipes, concrete over rebar), the city inspector has to sign it off. This page lists what's coming up, what passed or failed, and has a one-click link to the jurisdiction's own portal, which is still where the official request is made. AjaxOS keeps the record, ties each inspection to its schedule activity, and suggests what to request next. |
| [ajaxos/static/js/views/login.js](ajaxos/static/js/views/login.js) | Sign-in page. email + password. Two extras: - "First time here?" swaps the form for email + one-time setup code + the password you choose. An admin gives you the code when they add you (the very first admin of a live site uses the server's own code). The code works once; after that you just sign in. - In demo mode the page also lists one sample account per role (Admin, Executive, PM, Superintendent, Scheduler, Viewer); clicking one signs in as that person so you can see AjaxOS through their eyes. A link ending #/login?demo=admin signs straight in as that role's demo person. - A live site has no demo accounts. If it knows where the separate demo site is, it shows a "Demo" button that opens that site signed in as the demo administrator: made-up projects on another server, so nothing there can touch the live data. |
| [ajaxos/static/js/views/lookahead.js](ajaxos/static/js/views/lookahead.js) | Look-Ahead: the next 3 or 6 weeks of work, day by day - the sheet a superintendent walks the foremen through every week. rows are activities happening soon, grouped by company (or by area); columns are working days. A shaded square means "that crew should be working on this that day" according to the live schedule. Red squares are critical. Superintendents and schedulers can type a new % complete right in the row - it saves immediately and the whole schedule is recalculated. |
| [ajaxos/static/js/views/portfolio.js](ajaxos/static/js/views/portfolio.js) | Portfolio (company home): every project's health on one screen. the executive view. Totals across the company along the top, then one card per job showing how far along it is (vs. where the plan says it should be), whether it will finish on time, and whether it's heading over budget. Switch to a table to sort and filter. Click any job to open it. |
| [ajaxos/static/js/views/rfis.js](ajaxos/static/js/views/rfis.js) | RFIs (Requests For Information): questions to the design team. when the drawings don't answer a question ("which detail applies at grid C?"), the field asks the architect in writing. This page lists every RFI, who has it (ball in court), how long it's been open, and what it might cost in money or days. Because each RFI can point at a schedule activity, AjaxOS warns when an unanswered question is sitting on the critical path. |
| [ajaxos/static/js/views/schedule.js](ajaxos/static/js/views/schedule.js) | Schedule: a fast Gantt chart of the CPM schedule (P6 / Outbuild). each row is an activity; its bar runs from start to finish on the calendar along the top. Red bars are on the CRITICAL PATH (zero or negative float - if they slip, the job slips). The darker part of a bar is the work already done. Thin grey bars underneath are the original plan (baseline). Lines between bars are the logic ("this can't start until that finishes"). |
| [ajaxos/static/js/views/scorecard.js](ajaxos/static/js/views/scorecard.js) | Monthly Scorecard: the deliverables each project owes the region every month. a checklist per project per month (schedule update, cost review, RFI and submittal health report, client report...). Tick an item once the team has verified it exists, move its due date, leave a note or link. History shows how past months ended; Regional lines up every project for one month. Where AjaxOS already holds proof (a saved health review, a saved status report) it shows that next to the item, but never ticks it for you. Rules SC-1..3 live in services/scorecard.py. |
| [ajaxos/static/js/views/status_report.js](ajaxos/static/js/views/status_report.js) | Project Status Report: one validated report built from every system. press the page open and the report is built from the latest data - schedule from P6, submittals/RFIs/logs from Procore, money from CMiC - then fact-checked (do the systems agree?). "Save snapshot" freezes a copy with today's date so last month's report never changes. "Print / PDF" uses the browser's print dialog with a clean, paper-friendly layout. |
| [ajaxos/static/js/views/submittal_health.js](ajaxos/static/js/views/submittal_health.js) | Submittal & RFI Health: which open submittals and RFIs threaten the work. every open submittal and RFI is lined up against the date the work it feeds needs it. The risk queue lists the ones in trouble - Critical first, soonest first - and says why (rule SRH-1..6, services/submittal_health.py). The health index is a quick 0-100 signal. Save a review each week or month to build the trend. |
| [ajaxos/static/js/views/submittals.js](ajaxos/static/js/views/submittals.js) | Submittals: the register, tied to the schedule. a submittal is the paperwork (product data, shop drawings, samples) a subcontractor sends for the architect's approval before buying or building something. Procore tracks WHERE each one is; AjaxOS also knows WHEN it's needed - because each submittal is linked to the schedule activity it feeds. So the register can warn "approval + 150-day lead time lands 12 days after the rooftop units are supposed to be set" long before anyone's standing on a roof waiting. |
| [ajaxos/static/js/views/underbilling.js](ajaxos/static/js/views/underbilling.js) | Underbilling: the month-end Adjusted Underbillings schedule, from CMiC. "underbilled" means a job has cost more than we've billed the owner - we're carrying it on our own money. Each month CMiC's UNDERBILLING_CASHPOSITION export lists every job; this page builds the CFO's schedule from it with the BGI rules (services/underbilling_report.py): who's underbilled, by section, what changed since last month (from last month's stored export), and a data check that re-does every formula instead of trusting the file. Click a job to see each formula worked out and its AP split by category. Finance loads the month's export (.xlsx / .csv, or straight from BigQuery) and can download the whole report as Excel. |
| [deploy/azure/containerapp.yaml](deploy/azure/containerapp.yaml) | The AjaxOS container app, as Azure Container Apps should run it. Used once, the first time provision.sh creates it. the recipe for the box that runs AjaxOS in Azure: which image, how much computer (half a CPU, 1 GB), its settings, and a network drive (Azure Files) mounted at /data so the database survives restarts. Exactly one copy runs at most (SQLite wants a single writer), and none while nobody's using it (it wakes on the first visit). The __WORDS__ are filled in by provision.sh; the session key is made fresh and never stored here. |
| [deploy/azure/go-live.sh](deploy/azure/go-live.sh) | Switch the Azure AjaxOS from demo data to live mode: a fresh, empty database and real administrators. until now the site ran on made-up demo data that anyone could sign in to with the published demo password. This turns demo mode off and points AjaxOS at a NEW database file (the demo one is left untouched next to it), so nothing made-up comes along. The email addresses you give become administrators with no password yet. Each sets their own password once, on the sign-in page ("First time here? Use a setup code"), with a one-time setup code that this script makes and keeps only as an Azure secret: it is never printed, and nobody else sees it. Old demo sign-ins stop working at once (their sessions live in the demo database). |
| [deploy/azure/provision.sh](deploy/azure/provision.sh) | Put a new version of AjaxOS on Azure Container Apps, creating whatever is missing first. GitHub runs this after every change to main. The first time, it builds the whole home for AjaxOS in the AjaxOS resource group: a Container Apps environment (the neighbourhood), a storage account with a file share (the filing cabinet where the database lives), and the container app itself (the house). Every later time it only swaps in the new image. Everything is "create if missing", so running it twice is harmless. |
| [deploy/azure/setup-access.sh](deploy/azure/setup-access.sh) | One-time Azure setup so GitHub can deploy AjaxOS. Run it once in Azure Cloud Shell (the >_ button in the portal). GitHub needs a key to your Azure to put new versions of AjaxOS there. This makes a "robot" identity (a user-assigned managed identity) that GitHub may act as, but only when the request really comes from the main branch of AjaxAgents/AjaxOS (GitHub proves that with a signed token, so there is no password to steal). The robot may only touch the AjaxOS resource group. It also switches on the Azure services the app uses. |
| [deploy/azure/spend-cap.sh](deploy/azure/spend-cap.sh) | Keep the AjaxOS site under a monthly budget: email warnings, and switch the site OFF before the budget runs out. Azure budgets only send emails - they never stop anything by themselves. So this adds a small "off switch": - a monthly budget on the AjaxOS resource group (default $15) that emails you at 50%, and when the month looks like it will go over; - at STOP_AT percent (default 80%, $12) the budget also rings an "action group", which calls a tiny Logic App that STOPS the container apps (the site, and the demo site if there is one). A stopped app costs nothing; - a second Logic App starts it again at the start of each month, when the budget resets (on the 1st at 00:10, 06:10, 12:10 and 18:10 UTC: starting a running app changes nothing, and the extra tries cover a busy moment or a late alert from the month before). The Logic Apps may only stop/start this one app (a custom role with just those two permissions), nothing else. Azure's cost figures run 8-24 hours behind, which is why it stops at 80% and not 100%: the gap covers the delay. |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Ajax's project information lives in several systems that don't talk to each other: Procore (submittals, RFIs, daily logs, directory), Primavera P6 or Outbuild (the CPM schedule) and CMiC (job cost, billing, cash). AjaxOS is a hub: **connectors** pull each system's records and translate them into **one shared data model**; **services** run fixed, tested rules on that model (CPM, underbilling, delivery booking, cross-system checks); a **JSON API** serves it, permission-checked; and a **single-page website** presents it the way each person wants. |
| [docs/BIGQUERY.md](docs/BIGQUERY.md) | AjaxOS reads Ajax's CMiC data mart in BigQuery to fill the Budget, Change Orders, Billing & Cash, Underbilling and Status Report tools. It **only reads**. This page is for IT: how to set up the connection, and why AjaxOS can't change any data even if something goes wrong. |
| [docs/DEPLOY.md](docs/DEPLOY.md) | Three ways, from "see it now" to "the company website". |
| [docs/DESIGN.md](docs/DESIGN.md) | Procore's structure (top bar, project/tool pickers, tool pages with registers and detail panels), dressed in Ajax's own colours. Professional and quiet; the information is the interface. |
| [docs/ROADMAP.md](docs/ROADMAP.md) | What exists today is the **backbone**: the data model, the rules engines, the permissioned API, and a working, customizable website on demo data. Next, in rough order of value. |
| [preview/boot.js](preview/boot.js) | Browser preview boot: start Python in this tab, load AjaxOS into it, then start the normal website. this is the "no install" version of AjaxOS. Instead of a server, the page loads Python for the browser (Pyodide, cached after the first visit), writes the AjaxOS code into it, builds the demo database, and then runs exactly the same website files as the real server uses. Every click that would normally call the server calls the Python running right here instead (see bridge.py and the AjaxOSPreview hook in static/js/core/api.js). |
| [preview/bridge.py](preview/bridge.py) | The in-browser preview: run the real AjaxOS server inside a web page. |
| [preview/index.html](preview/index.html) | AjaxOS browser preview - the whole app running inside this page (no server, nothing to install). ELI5: shows a loading screen while boot.js starts Python in the browser, then the normal AjaxOS website takes over. Built by scripts/build_preview.py; don't edit the copy in build/. |
| [requirements.txt](requirements.txt) | AjaxOS server dependencies (Python 3.11+). Kept short on purpose. |
| [scripts/bigquery_schema.py](scripts/bigquery_schema.py) | List the tables and columns of a BigQuery dataset - names and types only, never any data. |
| [scripts/build_preview.py](scripts/build_preview.py) | Build the browser preview of AjaxOS: a folder of static files that runs the whole app in a web page. |
| [scripts/cheatsheet.py](scripts/cheatsheet.py) | Build the CheatSheet: the plain-English guide to every part of AjaxOS, linked line-by-line to the code. |
| [scripts/vendor_icons.py](scripts/vendor_icons.py) | Rebuild ajaxos/static/js/ui/icons.js from the Lucide icon set. |
| [start.bat](start.bat) | Start AjaxOS on Windows. Double-click this file. the first time, it makes a private copy of Python just for AjaxOS and installs what AjaxOS needs (about a minute). Then it starts the website and opens your browser. Close this window to stop AjaxOS. |
| [start.sh](start.sh) | Start AjaxOS on Mac/Linux: creates a private Python environment the first time, then runs the server. |
| [tests/conftest.py](tests/conftest.py) | Test setup: every test run gets its own throw-away database full of demo data. |
| [tests/test_accounts.py](tests/test_accounts.py) | Accounts on a real site: adding people, one-time setup codes, choosing a password, and slowing down guessing. |
| [tests/test_api.py](tests/test_api.py) | API tests: every live tool answers, and every lock holds. |
| [tests/test_bigquery.py](tests/test_bigquery.py) | Tests for the read-only BigQuery connection (CMiC data mart). |
| [tests/test_build_preview.py](tests/test_build_preview.py) | Tests for the browser-preview build's archive unpacking. |
| [tests/test_cheatsheet.py](tests/test_cheatsheet.py) | The CheatSheet stays complete and true to the code. |
| [tests/test_cmic_access.py](tests/test_cmic_access.py) | Who may see CMiC data, and the CMiC Data / My CMiC Jobs pages. |
| [tests/test_cpm.py](tests/test_cpm.py) | Tests for the CPM engine. Small hand-checkable schedules, so a person can verify every number. |
| [tests/test_health_lists.py](tests/test_health_lists.py) | Submittal & RFI Health: the project's own lists, where each list comes from (SRH-7), and adding projects by hand. |
| [tests/test_health_scorecard.py](tests/test_health_scorecard.py) | Tests for the Submittal & RFI Health rules (SRH-1..6, HI-1) and the monthly scorecard (SC-1..3). |
| [tests/test_live_mode.py](tests/test_live_mode.py) | Live mode: AjaxOS with demo mode off, as the real site runs before any outside system is connected. |
| [tests/test_preview_bridge.py](tests/test_preview_bridge.py) | The browser-preview bridge must drive the real app without a network server. |
| [tests/test_rules.py](tests/test_rules.py) | Tests for the ported business rules (BGI underbilling, Granted deliveries). |
| [tests/test_underbilling_api.py](tests/test_underbilling_api.py) | The company Underbilling routes: the stored CMiC months, loading an export, the Excel download. |
| [tests/test_underbilling_report.py](tests/test_underbilling_report.py) | BGI's own engine tests, ported: the same synthetic jobs, the same expected answers. |
| [tests/tests_support.py](tests/tests_support.py) | Synthetic CMiC export rows shared by the underbilling tests (the same made-up jobs BGI's tests use). |

[Back to contents](#contents)

## Every function

Every function, method and class, with the explanation written right above it in the code. Click a name to open its lines.

#### ajaxos/__main__.py

| Name | What it does |
| --- | --- |
| [`main()`](ajaxos/__main__.py#L17-L31) | Start AjaxOS from the command line (`python -m ajaxos`): read --host/--port/--reload, open a browser tab unless told not to, and run the web server. |

#### ajaxos/api/admin.py

| Name | What it does |
| --- | --- |
| [`integrations()`](ajaxos/api/admin.py#L28-L36) | `GET /api/integrations` List every outside-system connection (Procore, P6, Outbuild, CMiC) with its status and its last five sync runs. Admins only. |
| [`test_integration()`](ajaxos/api/admin.py#L39-L46) | `POST /api/integrations/{key}/test` Ask one connector to check it can reach its system (a harmless 'are you there?'), without copying any data. |
| [`sync_integration()`](ajaxos/api/admin.py#L49-L59) | `POST /api/integrations/{key}/sync/{pid}` Pull the latest data from one connector into one project now, and note it in the audit trail. |
| [`users()`](ajaxos/api/admin.py#L62-L67) | `GET /api/users` Everyone who can sign in, what role they have and whether they can see CMiC data, plus the list of roles to choose from. |
| [`_admin_view()`](ajaxos/api/admin.py#L70-L75) | A user as the Users page shows them: whether they can see CMiC data right now, and whether they have chosen a password yet or still hold an unused setup code. |
| [`NewPerson`](ajaxos/api/admin.py#L78-L83) | Who an admin is adding: their name, work email, job title and role. |
| [`add_user()`](ajaxos/api/admin.py#L86-L105) | `POST /api/users` Add a person. They get no password: the answer carries a one-time setup code (shown to the admin once, never stored) that the person uses on the sign-in page to choose their own. Audited. |
| [`new_setup_code()`](ajaxos/api/admin.py#L108-L120) | `POST /api/users/{uid}/setup-code` Give someone a fresh one-time setup code, e.g. when they forgot their password. Their old password stops working and they're signed out everywhere (rule ACC-5). Not for yourself, so an admin can't lock themselves out. |
| [`UserChange`](ajaxos/api/admin.py#L123-L126) | What an admin may change about a person: their role, and their CMiC access (auto = by email, always, or never). |
| [`change_user()`](ajaxos/api/admin.py#L129-L149) | `PATCH /api/users/{uid}` Change someone's role and/or whether they may see CMiC data. Every change is audited. |
| [`audit_log()`](ajaxos/api/admin.py#L152-L158) | `GET /api/audit` The last 200 things people changed, newest first, with names and project numbers filled in. Admins only. |
| [`companies()`](ajaxos/api/admin.py#L161-L168) | `GET /api/companies` Every company in the directory (subcontractors, suppliers, designers) with its contacts. |

#### ajaxos/api/auth.py

| Name | What it does |
| --- | --- |
| [`LoginBody`](ajaxos/api/auth.py#L32-L35) | What the sign-in form sends: an email and a password. |
| [`user_out()`](ajaxos/api/auth.py#L38-L42) | What the browser is allowed to know about a user (never the password hash). |
| [`_signed_in()`](ajaxos/api/auth.py#L45-L51) | Start a session for this person and hand the browser its cookie (HTTPS-only on the server, never readable by page scripts). |
| [`login()`](ajaxos/api/auth.py#L54-L68) | `POST /api/auth/login` Sign in: check the email and password, start a session and hand the browser its session cookie. Gives the same error (and takes the same time) for 'no such person' and 'wrong password' so nobody can fish for emails. |
| [`SetupBody`](ajaxos/api/auth.py#L71-L75) | What 'First time here?' sends: your email, the one-time setup code you were given, and the password you chose. |
| [`setup()`](ajaxos/api/auth.py#L78-L96) | `POST /api/auth/setup` Choose your password with a one-time setup code, then you're signed in. The code is used up (rules ACC-1 to ACC-3 in services/accounts.py); a wrong email or code gets one plain answer either way. |
| [`logout()`](ajaxos/api/auth.py#L99-L104) | `POST /api/auth/logout` Sign out: end the session on the server and tell the browser to forget its cookie. |
| [`me()`](ajaxos/api/auth.py#L107-L110) | `GET /api/auth/me` Who am I? The signed-in person's name, role and email, for the top bar. |
| [`demo_link()`](ajaxos/api/auth.py#L113-L117) | `GET /api/auth/demo-link` Where the separate demo site is (AJAXOS_DEMO_URL), for the sign-in page's Demo button. Empty when there's none, or when this server is itself the demo (it has its own demo accounts). |
| [`demo_accounts()`](ajaxos/api/auth.py#L120-L126) | `GET /api/auth/demo-accounts` The sign-in page lists these so people can try each role. Empty when demo mode is off. |

#### ajaxos/api/bigquery.py

| Name | What it does |
| --- | --- |
| [`_library_available()`](ajaxos/api/bigquery.py#L25-L32) | Is Google's BigQuery library installed on this server? (It's optional; without it the BigQuery page explains how to add it.) |
| [`_call()`](ajaxos/api/bigquery.py#L35-L44) | Run a BigQuery call, turning failures into messages an admin can act on. |
| [`status()`](ajaxos/api/bigquery.py#L47-L67) | `GET /api/integrations/bigquery` The BigQuery settings page: is it set up, which project/dataset, the last safety check of its credentials, and how the CMiC field map lines up. |
| [`run_check()`](ajaxos/api/bigquery.py#L70-L88) | `POST /api/integrations/bigquery/check` Run BQ-1..BQ-5 now, then check the field map against the real columns. |
| [`tables()`](ajaxos/api/bigquery.py#L91-L94) | `GET /api/integrations/bigquery/tables` List the tables in the CMiC dataset (names only - no data). |
| [`table_schema()`](ajaxos/api/bigquery.py#L97-L103) | `GET /api/integrations/bigquery/tables/{table}` List one table's columns (names and types only), marking which ones the CMiC field map already uses. |
| [`table_preview()`](ajaxos/api/bigquery.py#L106-L113) | `GET /api/integrations/bigquery/tables/{table}/preview` Show the first 20 rows of one table so an admin can check the mapping. Read-only, size-capped, and written to the audit trail. |

#### ajaxos/api/cheatsheet.py

| Name | What it does |
| --- | --- |
| [`allowed_files()`](ajaxos/api/cheatsheet.py#L33-L42) | Every file the CheatSheet may show, as repo-relative paths ('ajaxos/registry.py'). Worked out once. |
| [`code()`](ajaxos/api/cheatsheet.py#L45-L53) | `GET /api/cheatsheet/code` The text of one source file the CheatSheet links to. Anything not on the list is 'not found'. |

#### ajaxos/api/cmic.py

| Name | What it does |
| --- | --- |
| [`_month()`](ajaxos/api/cmic.py#L37-L47) | Which month-end to show: the one asked for (if it's loaded) or else the newest. None when no CMiC export is loaded yet. |
| [`_links()`](ajaxos/api/cmic.py#L50-L53) | CMiC job code -> AjaxOS project id, for projects this person can open. |
| [`_my_jobs()`](ajaxos/api/cmic.py#L56-L59) | The job codes this person follows, from their saved preference (ignores anything that isn't text). |
| [`_clean_codes()`](ajaxos/api/cmic.py#L62-L74) | Tidy a list of job codes typed or picked by a person: trim, refuse anything that doesn't look like a CMiC job code, drop repeats, and cap at 200. |
| [`jobs()`](ajaxos/api/cmic.py#L80-L97) | `GET /api/cmic/jobs` Every job in the month's CMiC export, and the values each filter can take. |
| [`job()`](ajaxos/api/cmic.py#L100-L108) | `GET /api/cmic/jobs/{code}` One CMiC job for one month-end: every figure, each formula worked out, AP by category, sub-jobs and its month-by- month history. |
| [`_history()`](ajaxos/api/cmic.py#L114-L125) | Underbilling by month for each job (only the active load of each month counts). |
| [`_report_out()`](ajaxos/api/cmic.py#L128-L132) | A saved report's label: its title, month-end, jobs and sections (not the figures - those are rebuilt when it's opened). |
| [`mine()`](ajaxos/api/cmic.py#L135-L151) | `GET /api/cmic/mine` Your followed jobs (latest month, with their history), the job list to pick from, and your reports. |
| [`Selection`](ajaxos/api/cmic.py#L154-L156) | The jobs a person follows, as a list of CMiC job codes. |
| [`save_mine()`](ajaxos/api/cmic.py#L159-L167) | `PUT /api/cmic/mine` Save which jobs you follow (just for you). |
| [`ReportBody`](ajaxos/api/cmic.py#L170-L175) | What 'Build report' sends: a title, the month-end, the jobs to include and which sections to show. |
| [`_own_report()`](ajaxos/api/cmic.py#L178-L183) | Fetch a saved report only if it belongs to this person; anyone else's report acts as if it doesn't exist. |
| [`create_report()`](ajaxos/api/cmic.py#L186-L200) | `POST /api/cmic/reports` Save a new report (title, month-end, jobs, sections) for this person. It becomes their 'last report', so the next one starts from the same jobs. |
| [`list_reports()`](ajaxos/api/cmic.py#L203-L207) | `GET /api/cmic/reports` This person's saved reports, newest first. |
| [`report_data()`](ajaxos/api/cmic.py#L210-L218) | The report's figures, rebuilt from the stored CMiC export for its month-end. |
| [`get_report()`](ajaxos/api/cmic.py#L221-L225) | `GET /api/cmic/reports/{rid}` Open one of your saved reports, with its figures rebuilt from the stored CMiC export for its month-end. |
| [`delete_report()`](ajaxos/api/cmic.py#L228-L235) | `DELETE /api/cmic/reports/{rid}` Delete one of your saved reports (the CMiC data itself is untouched). |
| [`report_workbook()`](ajaxos/api/cmic.py#L238-L283) | `GET /api/cmic/reports/{rid}/workbook` The report as an Excel file (base64 inside JSON so it also works in the browser preview). |

#### ajaxos/api/common.py

| Name | What it does |
| --- | --- |
| [`today()`](ajaxos/api/common.py#L16-L18) | One place to ask for today's date (tests can patch this). |
| [`row()`](ajaxos/api/common.py#L21-L25) | A database row as a plain dict, plus any extra computed fields. |
| [`audit()`](ajaxos/api/common.py#L28-L30) | Write a permanent 'who did what' note. Call it next to every change. |
| [`apply_changes()`](ajaxos/api/common.py#L33-L40) | Copy only the permitted fields from a request onto a record; return what actually changed. |
| [`_plain()`](ajaxos/api/common.py#L43-L45) | Dates become 'YYYY-MM-DD' text so the audit trail can store them; everything else is kept as is. |

#### ajaxos/api/field.py

| Name | What it does |
| --- | --- |
| [`list_logs()`](ajaxos/api/field.py#L32-L45) | `GET /api/projects/{pid}/daily-logs` A calendar's worth of days: which have a log, its status and headcount. |
| [`get_log()`](ajaxos/api/field.py#L48-L70) | `GET /api/projects/{pid}/daily-logs/{day}` One day's daily log for a project, with the deliveries, inspections and scheduled work for that day pulled in automatically. |
| [`CrewRow`](ajaxos/api/field.py#L73-L80) | One line of the manpower table: which company, trade, how many workers, how many hours, where. |
| [`LogBody`](ajaxos/api/field.py#L83-L90) | What saving a daily log sends: weather, notes, safety notes, delays, status and the manpower rows. |
| [`save_log()`](ajaxos/api/field.py#L93-L116) | `PUT /api/projects/{pid}/daily-logs/{day}` Create or replace the log for one day (manpower rows are replaced as a set). |
| [`_lookahead()`](ajaxos/api/field.py#L125-L132) | The unfinished activities starting in the next six weeks - the work a delivery can be tied to (rule R05 needs this). |
| [`list_deliveries()`](ajaxos/api/field.py#L135-L153) | `GET /api/projects/{pid}/deliveries` Deliveries booked between two dates (by default last week to two weeks out), each with the activity it feeds. |
| [`DeliveryBody`](ajaxos/api/field.py#L156-L170) | What a delivery booking sends: company, material, gate, date, time slot, pallets, site contact and the activity it's for. |
| [`_check()`](ajaxos/api/field.py#L173-L182) | Run the Granted delivery rules (services/deliveries.py) on a booking against every other booking and the look- ahead, and say approve / review / reject and why. |
| [`check_delivery()`](ajaxos/api/field.py#L185-L189) | `POST /api/projects/{pid}/deliveries/check` Dry run: what WOULD happen if this were booked? (The form calls this as you type.) |
| [`book_delivery()`](ajaxos/api/field.py#L192-L210) | `POST /api/projects/{pid}/deliveries` Book a delivery: run the delivery rules first, save it with their verdict as its status, and note it in the audit trail. |
| [`DeliveryStatusBody`](ajaxos/api/field.py#L213-L215) | The new status for a delivery (Approved, Rejected, Arrived, No-show...). |
| [`set_delivery_status()`](ajaxos/api/field.py#L218-L233) | `PATCH /api/projects/{pid}/deliveries/{did}` Change a delivery's status (approve it, mark it arrived...). Only known statuses are accepted, and the change is audited. |
| [`list_ahj()`](ajaxos/api/field.py#L239-L242) | `GET /api/ahj` Every building department (AHJ) with its inspection-scheduling portal link. |
| [`AHJBody`](ajaxos/api/field.py#L245-L251) | What editing an AHJ sends: name, jurisdiction, portal link, phone and notes. |
| [`add_ahj()`](ajaxos/api/field.py#L254-L266) | `POST /api/ahj` Add a building department and its inspection portal. Links must be https:// (same rule as editing). |
| [`update_ahj()`](ajaxos/api/field.py#L269-L281) | `PATCH /api/ahj/{aid}` Edit a building department's details. Portal links must be https:// so nobody can slip in a bad link. |
| [`list_inspections()`](ajaxos/api/field.py#L284-L298) | `GET /api/projects/{pid}/inspections` A project's inspections, each with the activity it holds up and the building department's portal link. |
| [`InspectionBody`](ajaxos/api/field.py#L301-L315) | What creating or editing an inspection sends: type, discipline, location, permit, dates, status, inspector, result. |
| [`create_inspection()`](ajaxos/api/field.py#L321-L339) | `POST /api/projects/{pid}/inspections` Add an inspection to a project. If no building department is picked, it reuses the one this job already uses. |
| [`update_inspection()`](ajaxos/api/field.py#L342-L359) | `PATCH /api/projects/{pid}/inspections/{iid}` Change an inspection (request it, schedule it, record the result). Fills in today's date when it is first marked Requested. |

#### ajaxos/api/financials.py

| Name | What it does |
| --- | --- |
| [`budget()`](ajaxos/api/financials.py#L22-L34) | `GET /api/projects/{pid}/budget` A project's budget by cost code with the worked-out columns (revised = original + approved changes, variance, uncommitted, % spent) and totals. |
| [`change_orders()`](ajaxos/api/financials.py#L37-L41) | `GET /api/projects/{pid}/change-orders` A project's change orders, in number order. |
| [`billing()`](ajaxos/api/financials.py#L44-L54) | `GET /api/projects/{pid}/billing` Every month-end with the BGI formulas applied (underbilled, cash position...). |

#### ajaxos/api/health.py

| Name | What it does |
| --- | --- |
| [`_imports()`](ajaxos/api/health.py#L35-L37) | The project's own lists (schedule, submittals, RFIs) kept for this tool, by kind. |
| [`live_available()`](ajaxos/api/health.py#L40-L45) | SRH-7: which lists can be read live right now - their system is connected, or demo data stands in for it. |
| [`live_available.up()`](ajaxos/api/health.py#L42-L44) | Is any of these connectors set up (or is this the demo)? |
| [`resolve_sources()`](ajaxos/api/health.py#L48-L63) | Where each list comes from for this report: the SRH-7 default, or a person's choice per list. |
| [`build()`](ajaxos/api/health.py#L66-L77) | Run the health rules on each list from the source chosen for it (live records or the project's own list). |
| [`_check_params()`](ajaxos/api/health.py#L80-L85) | Refuse nonsense settings: an unknown source, a look-ahead outside 1-365 days, a review allowance outside 0-180. |
| [`list_out()`](ajaxos/api/health.py#L88-L91) | A project list's summary for the page: which list, how many rows, where it came from, when and by whom. |
| [`snapshot_out()`](ajaxos/api/health.py#L94-L96) | A saved health snapshot without its bulky stored copy of every row. |
| [`report()`](ajaxos/api/health.py#L99-L115) | `GET /api/projects/{pid}/health` The Submittal & RFI Health report for a project: every open item scored for how urgently it threatens the work it feeds (rules SRH-1..6), where each list came from (SRH-7, or ?schedule=live/list&submittals=..&rfis=..), the project's own lists, and saved reviews. |
| [`summary()`](ajaxos/api/health.py#L118-L123) | `GET /api/projects/{pid}/health/summary` Small version for the Project Home widget: each list from its default source (SRH-7), default settings. |
| [`SnapshotBody`](ajaxos/api/health.py#L126-L132) | What 'Save review' sends: which date, the look-ahead and review allowance, and where each list comes from. |
| [`save_snapshot()`](ajaxos/api/health.py#L135-L158) | `POST /api/projects/{pid}/health/snapshots` Freeze the health report for a review date so it can be compared with later weeks (the trend line). Saving again for the same date and the same sources replaces that day's review instead of adding a second one. |
| [`delete_snapshot()`](ajaxos/api/health.py#L161-L171) | `DELETE /api/projects/{pid}/health/snapshots/{sid}` Remove one saved health snapshot. |
| [`_kind()`](ajaxos/api/health.py#L177-L181) | Refuse anything but the three lists with a 404 naming them. |
| [`_replace_list()`](ajaxos/api/health.py#L184-L192) | Swap in a new copy of one list for this project, noting how it arrived and who sent it. Caller audits and commits. |
| [`ImportBody`](ajaxos/api/health.py#L195-L198) | An uploaded CSV: its file name and its text. |
| [`import_csv()`](ajaxos/api/health.py#L201-L214) | `POST /api/projects/{pid}/health/imports/{kind}` Replace this project's schedule, submittal log or RFI log with a CSV file. |
| [`clear_imports()`](ajaxos/api/health.py#L217-L226) | `DELETE /api/projects/{pid}/health/imports` Forget all of this project's own lists, so the report goes back to the live records. |
| [`get_list()`](ajaxos/api/health.py#L229-L235) | `GET /api/projects/{pid}/health/lists/{kind}` One of the project's own lists, every row, plus where it came from (empty rows when there's none yet). |
| [`ListBody`](ajaxos/api/health.py#L238-L241) | A whole list pushed as JSON by another system (or a script): the rows, and optionally where they came from. |
| [`put_list()`](ajaxos/api/health.py#L244-L257) | `PUT /api/projects/{pid}/health/lists/{kind}` Replace one of the project's lists with rows sent as JSON - the same columns as the CSV templates, every row with a unique ID. This is the door for integrations and scripts that already have the data (e.g. a Procore or P6 export job) to feed the tool without a person uploading files. Audited like a CSV import. |
| [`RowBody`](ajaxos/api/health.py#L260-L262) | One row typed in on the page (the same columns as the CSV template for that list). |
| [`add_row()`](ajaxos/api/health.py#L265-L283) | `POST /api/projects/{pid}/health/lists/{kind}/rows` Add one row to a project list by hand (a missing activity, a submittal not in the export yet). Its ID must be new in that list. |
| [`delete_row()`](ajaxos/api/health.py#L286-L299) | `DELETE /api/projects/{pid}/health/lists/{kind}/rows/{row_id:path}` Take one row out of a project list by its ID. The list's other rows stay. |
| [`templates()`](ajaxos/api/health.py#L302-L305) | `GET /api/projects/{pid}/health/templates` The columns each list needs (the page turns these into downloadable CSV templates and the add-a-row form). |

#### ajaxos/api/meta.py

| Name | What it does |
| --- | --- |
| [`app_info()`](ajaxos/api/meta.py#L24-L31) | `GET /api/meta/app` Facts about this AjaxOS: its version, whether it's running on demo data, and how each connector is set up. |
| [`tools()`](ajaxos/api/meta.py#L34-L37) | `GET /api/meta/tools` The tools menu for this person: every tool with its group, status and what this person may do with it. |
| [`permissions()`](ajaxos/api/meta.py#L40-L43) | `GET /api/meta/permissions` The whole who-can-do-what grid (every role x every tool), for the Users & Permissions page. |
| [`PrefBody`](ajaxos/api/meta.py#L49-L51) | A saved preference's value (any JSON: a layout, a column order, a theme...). |
| [`get_prefs()`](ajaxos/api/meta.py#L54-L57) | `GET /api/prefs` Every preference this person has saved (layouts, columns, pins, theme), so the website can set itself up their way. |
| [`put_pref()`](ajaxos/api/meta.py#L60-L69) | `PUT /api/prefs/{key}` Save one preference for this person. |
| [`delete_pref()`](ajaxos/api/meta.py#L72-L79) | `DELETE /api/prefs/{key}` Forget one of this person's preferences (back to the default). |
| [`notifications()`](ajaxos/api/meta.py#L85-L89) | `GET /api/notifications` This person's 50 most recent notifications, newest first. |
| [`mark_read()`](ajaxos/api/meta.py#L92-L100) | `POST /api/notifications/{nid}/read` Mark one of your notifications as read. |
| [`mark_all_read()`](ajaxos/api/meta.py#L103-L110) | `POST /api/notifications/read-all` Mark all of your notifications as read. |
| [`search()`](ajaxos/api/meta.py#L116-L152) | `GET /api/search` Find projects, submittals, RFIs, activities and companies by number or words, across the user's projects. |

#### ajaxos/api/pm.py

| Name | What it does |
| --- | --- |
| [`_acts()`](ajaxos/api/pm.py#L26-L28) | Every activity in a project's schedule, by id - so submittals and RFIs can show the work they feed. |
| [`submittal_out()`](ajaxos/api/pm.py#L31-L48) | One submittal ready for the page: its fields plus the work it feeds, its procurement risk, and whether it's overdue to submit or late back from design. |
| [`list_submittals()`](ajaxos/api/pm.py#L51-L57) | `GET /api/projects/{pid}/submittals` A project's submittal register, by spec section. |
| [`get_submittal()`](ajaxos/api/pm.py#L60-L67) | `GET /api/projects/{pid}/submittals/{sid}` One submittal with its linked activity and risk. |
| [`SubmittalBody`](ajaxos/api/pm.py#L70-L85) | What creating or editing a submittal sends (spec section, title, type, status, dates, lead time, linked activity...). |
| [`create_submittal()`](ajaxos/api/pm.py#L91-L115) | `POST /api/projects/{pid}/submittals` Add a submittal. It gets the next number in its spec section, and the change is audited. |
| [`update_submittal()`](ajaxos/api/pm.py#L118-L138) | `PATCH /api/projects/{pid}/submittals/{sid}` Change a submittal (status, dates, who has it...). Each changed field goes in the audit trail. |
| [`rfi_out()`](ajaxos/api/pm.py#L144-L151) | One RFI ready for the page: its fields plus the work it affects, how many days it has been open and whether it's overdue. |
| [`list_rfis()`](ajaxos/api/pm.py#L154-L159) | `GET /api/projects/{pid}/rfis` A project's RFIs, newest first. |
| [`get_rfi()`](ajaxos/api/pm.py#L162-L169) | `GET /api/projects/{pid}/rfis/{rid}` One RFI with the work it affects. |
| [`RFIBody`](ajaxos/api/pm.py#L172-L189) | What creating or editing an RFI sends (subject, question, answer, status, who has it, due date, cost/schedule impact...). |
| [`create_rfi()`](ajaxos/api/pm.py#L195-L211) | `POST /api/projects/{pid}/rfis` Ask a new RFI: it gets the next number, today's date and your name. |
| [`update_rfi()`](ajaxos/api/pm.py#L214-L232) | `PATCH /api/projects/{pid}/rfis/{rid}` Change an RFI (answer it, close it...). Closing fills in today's date; each change is audited. |

#### ajaxos/api/projects.py

| Name | What it does |
| --- | --- |
| [`project_card()`](ajaxos/api/projects.py#L30-L64) | A project plus the headline numbers the Portfolio and project switcher show. |
| [`list_projects()`](ajaxos/api/projects.py#L67-L73) | `GET /api/projects` The projects this person can see (their team's, or all for company-wide roles), each as a summary card. |
| [`get_project()`](ajaxos/api/projects.py#L76-L80) | `GET /api/projects/{pid}` One project's summary card, if this person is on its team. |
| [`directory()`](ajaxos/api/projects.py#L83-L96) | `GET /api/projects/{pid}/directory` Everyone on the job: the Ajax team, plus every company that owns schedule activities, with contacts. |
| [`or_names()`](ajaxos/api/projects.py#L99-L101) | A database filter for 'company name is one of these'. |
| [`feed()`](ajaxos/api/projects.py#L104-L131) | `GET /api/projects/{pid}/feed` Recent happenings on the job, newest first, built from the records themselves. |
| [`NewProject`](ajaxos/api/projects.py#L137-L144) | A project an admin adds by hand: the Ajax job number, its name, client, place and stage. |
| [`add_project()`](ajaxos/api/projects.py#L147-L166) | `POST /api/projects` Add a project by hand (admins only - the same lock as Users & Permissions). Use the real Ajax job number (it must be new): it's what matches the job to the same one in Procore, P6 and CMiC once they're connected. Audited. |

#### ajaxos/api/reports.py

| Name | What it does |
| --- | --- |
| [`redact()`](ajaxos/api/reports.py#L26-L39) | Remove the money for people whose role can't open Budget. |
| [`live_report()`](ajaxos/api/reports.py#L42-L46) | `GET /api/projects/{pid}/status-report` The status report for a project, worked out right now, with money hidden from roles that can't see the budget. |
| [`SnapshotBody`](ajaxos/api/reports.py#L49-L52) | What 'Save snapshot' sends: on-demand or monthly, and an optional title. |
| [`take_snapshot()`](ajaxos/api/reports.py#L55-L69) | `POST /api/projects/{pid}/status-report/snapshots` Freeze today's status report (on demand, or as the monthly report) so it can be read later exactly as it was. |
| [`list_snapshots()`](ajaxos/api/reports.py#L72-L78) | `GET /api/projects/{pid}/status-report/snapshots` A project's saved status reports, newest first, with their overall health. |
| [`get_snapshot()`](ajaxos/api/reports.py#L81-L89) | `GET /api/projects/{pid}/status-report/snapshots/{sid}` Open one saved status report, exactly as it was when saved (money hidden from roles that can't see it). |

#### ajaxos/api/schedule.py

| Name | What it does |
| --- | --- |
| [`get_schedule()`](ajaxos/api/schedule.py#L29-L46) | `GET /api/projects/{pid}/schedule` A project's whole schedule for the Gantt: every activity, the links between them, and a summary (finish date, critical path, float). |
| [`ProgressBody`](ajaxos/api/schedule.py#L49-L54) | A progress update for one activity: % complete, days remaining, actual start and finish. |
| [`update_progress()`](ajaxos/api/schedule.py#L57-L89) | `PATCH /api/projects/{pid}/activities/{aid}` Record progress on one activity, then recalculate the whole schedule. |
| [`recalculate()`](ajaxos/api/schedule.py#L92-L104) | `POST /api/projects/{pid}/schedule/recalculate` Re-run the critical-path maths (CPM) on the whole schedule after changes. Refuses if the activity links go round in a loop. |

#### ajaxos/api/scorecard.py

| Name | What it does |
| --- | --- |
| [`_month()`](ajaxos/api/scorecard.py#L27-L32) | Which month to show ('2026-12'): the one asked for, or this month. Refuses anything that isn't YYYY-MM. |
| [`_items()`](ajaxos/api/scorecard.py#L35-L41) | The monthly checklist's items in order (adding the standard ones the first time), leaving out retired ones unless asked. |
| [`checklist()`](ajaxos/api/scorecard.py#L44-L59) | One project's checklist for one month: every item with its due date, done or not, who did it, and its status (SC-1). |
| [`project_scorecard()`](ajaxos/api/scorecard.py#L62-L72) | `GET /api/projects/{pid}/scorecard` A project's monthly scorecard: the checklist, hints from AjaxOS data that an item looks done, and the score. |
| [`EntryBody`](ajaxos/api/scorecard.py#L75-L80) | Ticking or editing one checklist item: done or not, a different due date, or a note. |
| [`update_entry()`](ajaxos/api/scorecard.py#L83-L111) | `PATCH /api/projects/{pid}/scorecard/{month}/{item_id}` Tick, untick or edit one checklist item for one month (who and when are recorded and audited). |
| [`history()`](ajaxos/api/scorecard.py#L114-L120) | `GET /api/projects/{pid}/scorecard-history` A project's score for every month it has entries, newest first. |
| [`regional()`](ajaxos/api/scorecard.py#L123-L135) | `GET /api/scorecard/regional` Every visible project's score for one month side by side - the regional scorecard. |
| [`export()`](ajaxos/api/scorecard.py#L138-L153) | `GET /api/scorecard/export` Every visible project x every month with entries (plus the chosen month) x every item, for a CSV. |
| [`ItemBody`](ajaxos/api/scorecard.py#L156-L161) | A new checklist item: its title, category, the day of the month it's due and where it comes from. |
| [`_can_edit_checklist()`](ajaxos/api/scorecard.py#L164-L167) | Only executives and administrators may change the shared checklist itself. |
| [`add_item()`](ajaxos/api/scorecard.py#L170-L184) | `POST /api/scorecard/items` Add an item to the shared monthly checklist (executives and admins only). |
| [`retire_item()`](ajaxos/api/scorecard.py#L187-L198) | `DELETE /api/scorecard/items/{item_id}` Retire (hide) a deliverable from now on; past months keep their records. |

#### ajaxos/api/underbilling.py

| Name | What it does |
| --- | --- |
| [`_month()`](ajaxos/api/underbilling.py#L34-L43) | Which month-end to show: the one asked for (if loaded) or else the newest. None when no export is loaded. |
| [`_excel()`](ajaxos/api/underbilling.py#L46-L51) | The few figures the Excel download needs for one job (underbilled, cost, billed, contract, cash, failed checks). |
| [`_projects()`](ajaxos/api/underbilling.py#L54-L57) | CMiC job code -> AjaxOS project id, for the projects this person can open. |
| [`schedule()`](ajaxos/api/underbilling.py#L60-L81) | `GET /api/company/underbilling` The month-end underbilling schedule built from the stored CMiC export with the BGI rules, compared with last month and checked formula by formula. |
| [`job()`](ajaxos/api/underbilling.py#L84-L91) | `GET /api/company/underbilling/jobs/{code}` One job's detail for the Underbilling page's drawer: figures, worked formulas, AP by category, sub-jobs, history. |
| [`ExportUpload`](ajaxos/api/underbilling.py#L94-L98) | An uploaded CMiC month-end export: file name, the file itself (base64) and, optionally, which month-end it is. |
| [`upload_export()`](ajaxos/api/underbilling.py#L101-L118) | `POST /api/company/underbilling/exports` Load a month's CMiC export (the same UNDERBILLING_CASHPOSITION file BGI reads). |
| [`refresh_from_bigquery()`](ajaxos/api/underbilling.py#L121-L142) | `POST /api/company/underbilling/refresh` Read this month's report straight from BigQuery (read-only; see docs/BIGQUERY.md). |
| [`ScheduleUpload`](ajaxos/api/underbilling.py#L145-L148) | An uploaded issued schedule (the CFO's report): file name and its text. |
| [`upload_schedule()`](ajaxos/api/underbilling.py#L151-L161) | `POST /api/company/underbilling/schedules` Load the CFO's issued schedule for a month, so it's checked against CMiC (X0, X1, S3, S4). |
| [`remove_schedule()`](ajaxos/api/underbilling.py#L164-L176) | `DELETE /api/company/underbilling/schedules/{as_of}` Stop using the issued schedule loaded for a month-end (kept on file, just switched off). |
| [`workbook()`](ajaxos/api/underbilling.py#L179-L190) | `GET /api/company/underbilling/workbook` The month's report as an Excel file (sent as base64 so it also works in the browser preview). |

#### ajaxos/config.py

| Name | What it does |
| --- | --- |
| [`_load_dotenv()`](ajaxos/config.py#L22-L36) | Read KEY=value lines from a `.env` file into the environment, if one exists. |
| [`_journal_mode()`](ajaxos/config.py#L45-L51) | The SQLite journal mode from AJAXOS_SQLITE_JOURNAL, refusing anything that isn't one of SQLite's own modes (it goes into a PRAGMA, so only known words may pass). |
| [`_flag()`](ajaxos/config.py#L54-L59) | Read an on/off setting. "1", "true", "yes" and "on" all mean on. |
| [`_domains()`](ajaxos/config.py#L67-L69) | A comma-separated list of email domains, cleaned up ("@Ajax.com, x.org" -> ("ajax.com", "x.org")). |
| [`_https()`](ajaxos/config.py#L72-L75) | An https:// address without a trailing slash, or "" for anything else (so a typo can't make an odd link). |
| [`_emails()`](ajaxos/config.py#L78-L80) | A comma-separated list of email addresses, lower-cased; anything without an @ is dropped. |
| [`Settings`](ajaxos/config.py#L83-L171) | Every setting AjaxOS reads at start-up, each from an environment variable with a safe default (database, secret key, demo mode, connector credentials, BigQuery limits, company email domains). Nothing secret lives in the code. |

#### ajaxos/connectors/base.py

| Name | What it does |
| --- | --- |
| [`SyncResult`](ajaxos/connectors/base.py#L24-L30) | What a sync did: did it work, a sentence for people, and how many records of each kind. |
| [`NotConnected`](ajaxos/connectors/base.py#L33-L34) | Raised when someone asks a connector for live data but it has no credentials. |
| [`Connector`](ajaxos/connectors/base.py#L37-L100) | The shape every outside-system connection follows (Procore, P6, Outbuild, CMiC): say whether it's set up, test the connection, and copy one project's data in, recording each run. |
| [`Connector.is_configured()`](ajaxos/connectors/base.py#L48-L50) | True when every credential needed for live mode is present. |
| [`Connector.mode()`](ajaxos/connectors/base.py#L52-L57) | 'live' when its credentials are set, otherwise 'demo' (made-up data) or 'off'. |
| [`Connector.status()`](ajaxos/connectors/base.py#L59-L69) | A plain summary for the Integrations page. |
| [`Connector.test_connection()`](ajaxos/connectors/base.py#L71-L75) | Make the cheapest possible call to prove the credentials work. Override per vendor. |
| [`Connector.sync_project()`](ajaxos/connectors/base.py#L77-L79) | Pull this project's records from the vendor and upsert them into our tables. |
| [`Connector.run_sync()`](ajaxos/connectors/base.py#L83-L100) | Run `sync_project`, record the attempt in SyncRun, and never let one failure crash the app. |

#### ajaxos/connectors/bigquery.py

| Name | What it does |
| --- | --- |
| [`BigQueryError`](ajaxos/connectors/bigquery.py#L74-L75) | Something went wrong talking to BigQuery; the message is safe to show an admin. |
| [`UnsafeConnection`](ajaxos/connectors/bigquery.py#L78-L79) | The connection failed a read-only check, so AjaxOS refuses to read through it. |
| [`ident()`](ajaxos/connectors/bigquery.py#L85-L89) | A column or table name, checked and wrapped in backticks. Anything odd is refused. |
| [`table_path()`](ajaxos/connectors/bigquery.py#L92-L98) | `project.dataset.table`, with every part checked. |
| [`assert_select_only()`](ajaxos/connectors/bigquery.py#L101-L118) | The last guard before a query leaves AjaxOS: one SELECT statement and nothing else. |
| [`build_select()`](ajaxos/connectors/bigquery.py#L121-L130) | SELECT `a`, `b` FROM `p.d.t` WHERE `x` = @w0 AND ... LIMIT n (values bound as @w0, @w1...). |
| [`plain()`](ajaxos/connectors/bigquery.py#L136-L148) | A BigQuery value as something JSON can carry (for previews and the API). |
| [`_param_value()`](ajaxos/connectors/bigquery.py#L156-L169) | Turn a query parameter into the exact type BigQuery expects (whole number, exact decimal, decimal, date...), so values are always sent as parameters, never pasted into SQL. |
| [`_bigquery()`](ajaxos/connectors/bigquery.py#L175-L182) | The Google library, imported only when needed. |
| [`load_read_only_credentials()`](ajaxos/connectors/bigquery.py#L185-L223) | Load the service account from the server settings, limited to the read-only scope (BQ-1, BQ-2). |
| [`credential_scopes()`](ajaxos/connectors/bigquery.py#L226-L228) | Which permissions ('scopes') a set of Google credentials asks for - used to prove they are read-only. |
| [`is_service_identity()`](ajaxos/connectors/bigquery.py#L231-L238) | True for a service account or Workload Identity Federation; False for a person's sign-in. |
| [`Check`](ajaxos/connectors/bigquery.py#L244-L251) | One read-only check (BQ-1..BQ-5): pass/fail and the evidence. |
| [`SafetyReport`](ajaxos/connectors/bigquery.py#L254-L267) | The result of the read-only safety check: passed or not, when, which account, each check's verdict, and the tables it looked at. |
| [`SafetyReport.as_dict()`](ajaxos/connectors/bigquery.py#L264-L267) | The safety report as plain data for the BigQuery settings page. |
| [`ReadOnlyBigQuery`](ajaxos/connectors/bigquery.py#L270-L418) | The only door AjaxOS has into BigQuery. Every read goes through `_require_safe()` first. |
| [`ReadOnlyBigQuery.__init__()`](ajaxos/connectors/bigquery.py#L273-L283) | Remember which project, dataset, region and query-size cap to use (from settings unless given), and how to make the Google client. Nothing connects yet. |
| [`ReadOnlyBigQuery.is_configured()`](ajaxos/connectors/bigquery.py#L287-L289) | Is everything needed set: a project, a dataset and service-account credentials? |
| [`ReadOnlyBigQuery._real_client()`](ajaxos/connectors/bigquery.py#L291-L300) | Make the real Google client with read-only credentials and the read-only scope, and refuse if the library tries to widen that scope (lock BQ-1). |
| [`ReadOnlyBigQuery.client()`](ajaxos/connectors/bigquery.py#L302-L308) | The Google client, made the first time it's needed and then reused. |
| [`ReadOnlyBigQuery.ref()`](ajaxos/connectors/bigquery.py#L310-L313) | project.dataset.table, checked (the form the client's methods take). |
| [`ReadOnlyBigQuery.check()`](ajaxos/connectors/bigquery.py#L317-L347) | Run BQ-1..BQ-5 and remember the result. `tables` defaults to every table in the dataset. |
| [`ReadOnlyBigQuery._require_safe()`](ajaxos/connectors/bigquery.py#L349-L358) | Refuse to read unless every check passed recently and covered this table. |
| [`ReadOnlyBigQuery.tables()`](ajaxos/connectors/bigquery.py#L362-L371) | Every table in the dataset with its size (metadata only, no data). |
| [`ReadOnlyBigQuery.schema()`](ajaxos/connectors/bigquery.py#L373-L377) | A table's columns: name, type, mode, description (metadata only). |
| [`ReadOnlyBigQuery.preview()`](ajaxos/connectors/bigquery.py#L379-L386) | The first rows of a table, read page-wise (no query, no BigQuery cost). |
| [`ReadOnlyBigQuery.select()`](ajaxos/connectors/bigquery.py#L388-L410) | Read `columns` from `table`, filtered by exact matches. Built, guarded and capped here. |
| [`ReadOnlyBigQuery._module()`](ajaxos/connectors/bigquery.py#L412-L414) | Google's BigQuery library (only imported when actually used, so AjaxOS runs without it). |
| [`ReadOnlyBigQuery.last_report()`](ajaxos/connectors/bigquery.py#L416-L418) | The most recent safety check's result, if one has run. |
| [`shared()`](ajaxos/connectors/bigquery.py#L425-L430) | The one ReadOnlyBigQuery the whole server shares (so the safety check runs once, not per request). |

#### ajaxos/connectors/cmic.py

| Name | What it does |
| --- | --- |
| [`CMiCConnector`](ajaxos/connectors/cmic.py#L32-L138) | The CMiC connection. CMiC's data lives in a BigQuery data mart, so this reads it through the read-only BigQuery client and the CMiC field map. |
| [`CMiCConnector.is_configured()`](ajaxos/connectors/cmic.py#L41-L43) | Is BigQuery set up (project, dataset, credentials)? |
| [`CMiCConnector.field_map()`](ajaxos/connectors/cmic.py#L45-L48) | The CMiC field map: which BigQuery table and column holds each AjaxOS figure, plus any problems with the map file. |
| [`CMiCConnector.mapped_tables()`](ajaxos/connectors/cmic.py#L50-L53) | The BigQuery tables the field map uses (names only). |
| [`CMiCConnector.test_connection()`](ajaxos/connectors/cmic.py#L55-L68) | Run the read-only checks (BQ-1..BQ-5) on the tables the map uses (or every table). |
| [`CMiCConnector.sync_project()`](ajaxos/connectors/cmic.py#L70-L121) | Copy one project's CMiC figures (budget, change orders, billing months) in from BigQuery using the field map: read-only queries, filtered to this job, matched by (source, source_id). |
| [`CMiCConnector.read_underbilling_report()`](ajaxos/connectors/cmic.py#L123-L138) | Every job's row of CMiC's month-end UNDERBILLING_CASHPOSITION report, straight from BigQuery. |

#### ajaxos/connectors/cmic_mapping.py

| Name | What it does |
| --- | --- |
| [`Kind`](ajaxos/connectors/cmic_mapping.py#L35-L42) | One kind of record the map can fill: its AjaxOS table, the fields it may set, and its key. |
| [`field_type()`](ajaxos/connectors/cmic_mapping.py#L63-L71) | money, date, int or text - decided by the AjaxOS field name (money fields end in _cents). |
| [`Entry`](ajaxos/connectors/cmic_mapping.py#L74-L88) | One line of the CMiC field map: which kind of record, which BigQuery table, which column holds the job number, which column feeds each AjaxOS field, any fixed filters, and whether money is in dollars or cents. |
| [`Entry.columns()`](ajaxos/connectors/cmic_mapping.py#L85-L88) | Every column to read, each once, in a stable order. |
| [`parse()`](ajaxos/connectors/cmic_mapping.py#L91-L126) | Turn the JSON map into entries, plus a list of plain-English problems (empty = fine). |
| [`load()`](ajaxos/connectors/cmic_mapping.py#L129-L141) | Read the map file. (None, [why]) when there isn't a usable one yet. |
| [`check_columns()`](ajaxos/connectors/cmic_mapping.py#L144-L155) | Problems where the map names a table or column that isn't in BigQuery. |
| [`to_cents()`](ajaxos/connectors/cmic_mapping.py#L161-L171) | A money amount as whole cents, rounded half-up (never via floating point). |
| [`to_date()`](ajaxos/connectors/cmic_mapping.py#L174-L193) | Read a date from whatever BigQuery hands back (a date, a timestamp, or text like 2026-11-30 or 11/30/2026). Blank stays blank. |
| [`convert()`](ajaxos/connectors/cmic_mapping.py#L196-L210) | One BigQuery row -> {AjaxOS field: value}. |
| [`combine()`](ajaxos/connectors/cmic_mapping.py#L213-L231) | Group converted rows by the record key, adding up money and whole numbers within a key. |

#### ajaxos/connectors/outbuild.py

| Name | What it does |
| --- | --- |
| [`OutbuildConnector`](ajaxos/connectors/outbuild.py#L21-L35) | The Outbuild schedule connection - waiting on API access from Outbuild, so it only reports that it isn't built yet. |
| [`OutbuildConnector.is_configured()`](ajaxos/connectors/outbuild.py#L29-L31) | Are the Outbuild address and API key set? |
| [`OutbuildConnector.sync_project()`](ajaxos/connectors/outbuild.py#L33-L35) | Not built yet: says so instead of pretending to sync. |

#### ajaxos/connectors/p6.py

| Name | What it does |
| --- | --- |
| [`_d()`](ajaxos/connectors/p6.py#L34-L36) | Read a P6 date-time ('2026-12-01T08:00:00') as a plain date. |
| [`P6Connector`](ajaxos/connectors/p6.py#L39-L107) | The Primavera P6 connection: reads a project's activities and their links from P6's REST API. |
| [`P6Connector.is_configured()`](ajaxos/connectors/p6.py#L47-L49) | Are the P6 address, user name and password set? |
| [`P6Connector._client()`](ajaxos/connectors/p6.py#L51-L55) | Sign in; P6 answers with a session cookie that the client keeps for later calls. |
| [`P6Connector.test_connection()`](ajaxos/connectors/p6.py#L57-L65) | Ask P6 for its project list to prove the connection works. |
| [`P6Connector.sync_project()`](ajaxos/connectors/p6.py#L67-L107) | Copy one project's activities and links in from P6, then re-run the critical-path maths so float and the finish date are current. |

#### ajaxos/connectors/procore.py

| Name | What it does |
| --- | --- |
| [`_d()`](ajaxos/connectors/procore.py#L34-L41) | Procore sends dates as 'YYYY-MM-DD' or full timestamps; keep just the day. |
| [`ProcoreClient`](ajaxos/connectors/procore.py#L44-L84) | A tiny Procore REST client: gets a token, adds the right headers, follows pages. |
| [`ProcoreClient.__init__()`](ajaxos/connectors/procore.py#L47-L53) | Remember the Procore app's id, secret, company and address. The access token is fetched when first needed. |
| [`ProcoreClient._auth_header()`](ajaxos/connectors/procore.py#L55-L66) | Fetch (or reuse) an access token using the client-credentials grant. |
| [`ProcoreClient.get()`](ajaxos/connectors/procore.py#L68-L72) | One GET request to Procore's API with a valid access token; stops with an error if Procore says no. |
| [`ProcoreClient.paged()`](ajaxos/connectors/procore.py#L74-L84) | Yield every record from a list endpoint, one page at a time. |
| [`ProcoreConnector`](ajaxos/connectors/procore.py#L87-L160) | The Procore connection: submittals, RFIs, daily logs, directory, documents, drawings and photos. |
| [`ProcoreConnector.is_configured()`](ajaxos/connectors/procore.py#L95-L97) | Are the Procore app id, secret and company id set? |
| [`ProcoreConnector.client()`](ajaxos/connectors/procore.py#L99-L102) | A Procore API client using the server's settings. |
| [`ProcoreConnector.test_connection()`](ajaxos/connectors/procore.py#L104-L112) | Ask Procore for the company's project list to prove the connection works. |
| [`ProcoreConnector.sync_project()`](ajaxos/connectors/procore.py#L114-L160) | Copy one project's submittals and RFIs in from Procore, updating ones already copied (matched by Procore's own id). |

#### ajaxos/db.py

| Name | What it does |
| --- | --- |
| [`init_db()`](ajaxos/db.py#L42-L47) | Create every table described in models.py that does not exist yet, and add any new columns. |
| [`add_missing_columns()`](ajaxos/db.py#L50-L74) | Add columns that models.py has but an existing database doesn't (a tiny, add-only migration). |
| [`get_session()`](ajaxos/db.py#L77-L80) | FastAPI dependency: lend a request one database session, then close it. |

#### ajaxos/main.py

| Name | What it does |
| --- | --- |
| [`SecurityMiddleware`](ajaxos/main.py#L44-L90) | Two safety rules applied to every request. |
| [`SecurityMiddleware.__init__()`](ajaxos/main.py#L60-L62) | Wrap the app: every request passes through this guard first. |
| [`SecurityMiddleware.__call__()`](ajaxos/main.py#L64-L90) | For each request: refuse changes to the API that lack the X-AjaxOS: 1 header (stops other websites making your browser act for you), then add the safety headers (content security policy, no-sniff, caching rules) to every reply. |
| [`SecurityMiddleware.__call__.send_with_headers()`](ajaxos/main.py#L80-L88) | Add the safety headers as the reply goes out, plus a caching rule: API answers are never stored, website files are re-checked each visit. |
| [`lifespan()`](ajaxos/main.py#L93-L114) | Runs once when the server starts: build tables, then either add demo data (demo mode, and only into a demo database - rule ACC-6) or make sure the named administrators exist (live mode). |
| [`create_app()`](ajaxos/main.py#L117-L139) | Build the app. `serve_website=False` gives just the API (the browser preview serves the page itself). |
| [`create_app.health()`](ajaxos/main.py#L126-L129) | `GET /api/health` A tiny 'are you alive?' answer for uptime checks and the deployment platform. |

#### ajaxos/models.py

| Name | What it does |
| --- | --- |
| [`utcnow()`](ajaxos/models.py#L22-L28) | The current time in UTC (one helper so every timestamp is made the same way). |
| [`SourceMixin`](ajaxos/models.py#L31-L36) | Bookkeeping shared by every record that comes from an outside system. |
| [`User`](ajaxos/models.py#L42-L64) | Someone who can sign in to AjaxOS. `role` decides which tools they can open. |
| [`LoginSession`](ajaxos/models.py#L67-L73) | A signed-in browser. The cookie holds `token`; deleting the row signs the browser out. |
| [`Preference`](ajaxos/models.py#L76-L86) | A user's saved choices (dashboard layout, pinned tools, table columns, theme...). |
| [`AuditEvent`](ajaxos/models.py#L89-L98) | A permanent note of who changed what, and when. Nothing is edited silently. |
| [`Notification`](ajaxos/models.py#L101-L112) | A message in someone's bell menu (e.g. 'RFI 031 is now in your court'). |
| [`Company`](ajaxos/models.py#L118-L127) | A firm we work with: subcontractor, supplier, architect, owner... |
| [`Contact`](ajaxos/models.py#L130-L138) | A person at one of those companies. |
| [`Project`](ajaxos/models.py#L144-L170) | One job. Holds the IDs that link it to the same job inside Procore, P6 and CMiC. |
| [`ProjectMember`](ajaxos/models.py#L173-L177) | Which users are on which project team (admins and executives see every project). |
| [`Activity`](ajaxos/models.py#L183-L210) | One line of the schedule (a task or a milestone). |
| [`ActivityLink`](ajaxos/models.py#L213-L221) | 'B can't start until A finishes' (plus a lag in working days). FS = finish-to-start. |
| [`Submittal`](ajaxos/models.py#L227-L249) | A package a subcontractor sends for the design team's approval before buying/installing. |
| [`RFI`](ajaxos/models.py#L252-L276) | A Request For Information: a question to the design team about the drawings/specs. |
| [`DailyLog`](ajaxos/models.py#L282-L294) | The superintendent's record of one day on site. |
| [`ManpowerEntry`](ajaxos/models.py#L297-L307) | One company's crew on one daily log (headcount x hours). |
| [`Delivery`](ajaxos/models.py#L310-L329) | A booked truck delivery (rules ported from the Granted gate-control app). |
| [`AHJ`](ajaxos/models.py#L332-L340) | An Authority Having Jurisdiction (the building department) and its inspection portal. |
| [`Inspection`](ajaxos/models.py#L343-L360) | A request for the AHJ (or a third party) to come inspect work. |
| [`BudgetLine`](ajaxos/models.py#L366-L378) | One cost code of the project budget (a row in the CMiC job cost report). |
| [`ChangeOrder`](ajaxos/models.py#L381-L393) | A change to the owner contract (adds/removes money and/or days). |
| [`BillingPeriod`](ajaxos/models.py#L396-L410) | Month-end money position for one job (the same figures BGI's underbilling report reads). |
| [`SyncRun`](ajaxos/models.py#L416-L426) | One attempt by a connector to pull data in (shown on the Integrations page). |
| [`ReportSnapshot`](ajaxos/models.py#L432-L441) | A frozen copy of a Project Status Report, so last month's report never changes. |
| [`HealthImport`](ajaxos/models.py#L447-L461) | A project's own copy of one list for the health tool (schedule, submittal log or RFI log): a CSV export, rows pushed as JSON by another system, or rows typed in on the page. |
| [`HealthSnapshot`](ajaxos/models.py#L464-L482) | A saved health review (weekly check or monthly IOR), so trends can be compared over time. |
| [`ScorecardItem`](ajaxos/models.py#L488-L498) | One recurring monthly deliverable (e.g. "Updated master schedule", due the 5th), shared by every project. |
| [`ScorecardEntry`](ajaxos/models.py#L501-L514) | One project's status for one deliverable in one month (at most one row per project, month and item). |
| [`CmicExportLoad`](ajaxos/models.py#L520-L537) | One load of CMiC's month-end UNDERBILLING_CASHPOSITION export (from a file or from BigQuery). |
| [`CmicJobRecord`](ajaxos/models.py#L540-L551) | One job's row of a CMiC export, kept exactly as CMiC gave it (every rule re-runs on `record`). |
| [`IssuedSchedule`](ajaxos/models.py#L554-L563) | The month-end Adjusted Underbillings schedule as the CFO issued it (BGI's schedule CSV), for the X checks. |
| [`CmicReport`](ajaxos/models.py#L566-L579) | A report someone built on the My CMiC Jobs page: which jobs, which month-end, which sections. |

#### ajaxos/registry.py

| Name | What it does |
| --- | --- |
| [`Tool`](ajaxos/registry.py#L36-L55) | One tool on the menu: its id, name, group, icon, whether it's live or under construction, where its data comes from, which roles may read or change it, and any extra lock (like the CMiC company-email gate). |
| [`needs_of()`](ajaxos/registry.py#L163-L165) | The connectors this tool needs for real data (any one of them): its own `needs`, or what its source implies. |
| [`waiting_for()`](ajaxos/registry.py#L168-L175) | In live mode, the names of the systems this tool is still waiting for (["Procore"]); empty when it can run. |
| [`tool_status()`](ajaxos/registry.py#L178-L183) | Whether a tool opens right now: "live", or "construction" when it isn't built yet OR (live mode) the system it needs isn't connected. The menus and the server guard (security.require) both use this, so they always agree. |
| [`permission()`](ajaxos/registry.py#L190-L201) | How much a role may do in a tool: "none", "read", "write" or "admin". |
| [`allows()`](ajaxos/registry.py#L204-L206) | True when `role` has at least `needed` level in `tool_id` (the role alone; see user_allows). |
| [`email_domain()`](ajaxos/registry.py#L209-L215) | The part after the LAST @, lower-cased ("pat@ajaxbuildingcompany.com" -> "ajaxbuildingcompany.com"). |
| [`gate_open()`](ajaxos/registry.py#L218-L232) | Does this person pass a tool's extra lock? |
| [`user_permission()`](ajaxos/registry.py#L235-L241) | What this person may do in a tool: their role's level, or "none" if the tool's gate is shut. |
| [`user_allows()`](ajaxos/registry.py#L244-L246) | True when this person (role AND gate) has at least `needed` level in `tool_id`. |
| [`tools_for()`](ajaxos/registry.py#L249-L267) | Every tool, each tagged with what this person may do in it (the frontend greys out 'none'). |
| [`permission_matrix()`](ajaxos/registry.py#L270-L276) | Role x tool grid for the Users & Permissions page. |

#### ajaxos/security.py

| Name | What it does |
| --- | --- |
| [`hash_password()`](ajaxos/security.py#L40-L44) | Scramble a password with a random salt. The result is safe to store. |
| [`verify_password()`](ajaxos/security.py#L47-L57) | True when `password` scrambles to the same value we stored. Never raises; an empty `stored` (no password chosen yet) never matches anything. |
| [`waste_a_check()`](ajaxos/security.py#L63-L69) | Do a full password check against a throw-away hash, so 'no such person' takes as long as 'wrong password' and the timing can't reveal who has an account. |
| [`Throttle`](ajaxos/security.py#L72-L107) | Counts recent failed tries per key (an email address) and says when a key has had too many. |
| [`Throttle.__init__()`](ajaxos/security.py#L79-L82) | `limit` failures within `window_seconds` and the key has to wait until the oldest one ages out. |
| [`Throttle._recent()`](ajaxos/security.py#L84-L92) | This key's failures still inside the window (older ones are forgotten). |
| [`Throttle.blocked()`](ajaxos/security.py#L94-L96) | Has this key used up its tries for now? |
| [`Throttle.fail()`](ajaxos/security.py#L98-L103) | Note one more failed try for this key (and tidy up, so the list can't grow without end). |
| [`Throttle.clear()`](ajaxos/security.py#L105-L107) | Forget this key's failures (after a successful sign-in). |
| [`start_session()`](ajaxos/security.py#L113-L122) | Create a new login for `user` and return it (the caller sets the cookie). |
| [`end_session()`](ajaxos/security.py#L125-L132) | Sign a browser out by deleting its token. |
| [`end_user_sessions()`](ajaxos/security.py#L135-L138) | Sign one person out everywhere (every browser), e.g. when their password is reset. The caller commits. |
| [`current_user()`](ajaxos/security.py#L141-L150) | FastAPI dependency: who is making this request? Answers 401 if nobody is signed in. |
| [`require()`](ajaxos/security.py#L153-L174) | Build a guard: the request continues only if the user's role allows `level` on `tool_id` and they pass the tool's extra lock, if it has one (registry.gate_open: CMiC data needs a company email). |
| [`require.guard()`](ajaxos/security.py#L160-L172) | The check FastAPI runs before the route: is the tool turned on, is this person's role allowed this level on it, and are they past the tool's extra lock? If not, a clear 403 saying which. |
| [`sees_all_projects()`](ajaxos/security.py#L180-L182) | Admins and executives see the whole portfolio; everyone else sees their own teams. |
| [`visible_project_ids()`](ajaxos/security.py#L185-L189) | IDs of the projects this user is allowed to open. |
| [`load_project()`](ajaxos/security.py#L192-L200) | Fetch a project, or answer 404 when it doesn't exist or the user isn't on its team. |

#### ajaxos/services/accounts.py

| Name | What it does |
| --- | --- |
| [`normalize_code()`](ajaxos/services/accounts.py#L44-L46) | A setup code as typed, made comparable: capitals, no spaces or dashes ("abcd-efgh" -> "ABCDEFGH"). |
| [`code_hash()`](ajaxos/services/accounts.py#L49-L51) | The scramble of a setup code that we store instead of the code (sha256 is enough: codes are long and random). |
| [`new_setup_code()`](ajaxos/services/accounts.py#L54-L57) | A fresh random setup code, like "K7QM-2XRA-9DPW" (12 characters, about 59 bits of chance). |
| [`_aware()`](ajaxos/services/accounts.py#L60-L62) | Treat a time read back from the database as UTC (SQLite forgets the time zone). |
| [`setup_pending()`](ajaxos/services/accounts.py#L65-L68) | Does this person hold an unused, unexpired admin-issued setup code? |
| [`issue_setup_code()`](ajaxos/services/accounts.py#L71-L84) | Give a person a new one-time setup code and return it (shown once to the admin, never stored). |
| [`setup_code_ok()`](ajaxos/services/accounts.py#L87-L93) | Is `code` a valid setup code for this person right now? (ACC-1 for admin-issued codes, ACC-2 for the server's.) |
| [`server_code_ok()`](ajaxos/services/accounts.py#L96-L100) | ACC-2: is `code` the server's own setup code, for a named admin who hasn't already used this very code? |
| [`password_problem()`](ajaxos/services/accounts.py#L103-L111) | Why this new password isn't allowed (ACC-3), or None when it's fine. |
| [`finish_setup()`](ajaxos/services/accounts.py#L114-L121) | Save the person's chosen password and use up the setup code they used (it can't be used again). Caller commits. |
| [`name_from_email()`](ajaxos/services/accounts.py#L124-L127) | A first guess at someone's name from their address ("jack.lund@x.com" -> "Jack Lund"); they're an admin anyway. |
| [`ensure_admins()`](ajaxos/services/accounts.py#L130-L146) | Make sure every AJAXOS_ADMIN_EMAILS address has an account and is an administrator. Returns the emails it added. |
| [`is_demo_database()`](ajaxos/services/accounts.py#L149-L155) | ACC-6: may demo data go into this database? Only if it's empty or every account in it is a demo account. |

#### ajaxos/services/cmic_snapshots.py

| Name | What it does |
| --- | --- |
| [`json_safe()`](ajaxos/services/cmic_snapshots.py#L32-L42) | A BigQuery or spreadsheet value as plain JSON (decimals keep every digit as text). |
| [`records_from_file()`](ajaxos/services/cmic_snapshots.py#L48-L67) | (records, header, sheet) from an uploaded .xlsx (sheet UNDERBILLING_DATA, else the first) or .csv. |
| [`store_export()`](ajaxos/services/cmic_snapshots.py#L73-L96) | Check an export with the BGI engine, then keep it as that month's figures. Raises ReportError. |
| [`feed_billing()`](ajaxos/services/cmic_snapshots.py#L99-L116) | Write CMiC's month-end figures into each matching AjaxOS project's Billing & Cash (by CMiC job code). |
| [`store_schedule()`](ajaxos/services/cmic_snapshots.py#L119-L128) | Keep the CFO's issued schedule for its month (the X checks compare it with CMiC). |
| [`months()`](ajaxos/services/cmic_snapshots.py#L134-L136) | Every month-end that has a CMiC export loaded, oldest first. |
| [`active_load()`](ajaxos/services/cmic_snapshots.py#L139-L142) | The export in use for a month-end (the newest active one if it was loaded more than once). |
| [`export_for()`](ajaxos/services/cmic_snapshots.py#L145-L153) | A month-end's stored CMiC rows read back into the underbilling engine's Export (jobs, sub-jobs, problems), plus which load they came from. |
| [`issued_schedule()`](ajaxos/services/cmic_snapshots.py#L156-L159) | The CFO's issued schedule in use for a month-end, if one was loaded. |
| [`load_info()`](ajaxos/services/cmic_snapshots.py#L162-L167) | A loaded export's label: month-end, where it came from, file name, who loaded it, how many jobs, any problems. |
| [`report()`](ajaxos/services/cmic_snapshots.py#L170-L192) | The full underbilling report for one month-end: schedule, checks, sources. |
| [`workbook()`](ajaxos/services/cmic_snapshots.py#L198-L248) | The month-end report as an .xlsx: Schedule, Jobs, AP by category, Data check, About. |
| [`job_detail()`](ajaxos/services/cmic_snapshots.py#L254-L268) | Everything about one job for one month-end: figures, every formula worked out, AP by category, sub-jobs, and its underbilling month by month. Shared by Underbilling, CMiC Data and My CMiC Jobs. |
| [`bands()`](ajaxos/services/cmic_snapshots.py#L276-L284) | (underbilling band, contract size band) - the buckets the CMiC Data filters offer. |
| [`job_rows()`](ajaxos/services/cmic_snapshots.py#L287-L316) | One flat row per job for a month-end: every CMiC figure plus what AjaxOS works out from them. |

#### ajaxos/services/cpm.py

| Name | What it does |
| --- | --- |
| [`to_index()`](ajaxos/services/cpm.py#L33-L37) | Date -> working-day number. Weekends round forward to the next Monday. |
| [`from_index()`](ajaxos/services/cpm.py#L40-L43) | Working-day number -> date (always a weekday). |
| [`workdays_between()`](ajaxos/services/cpm.py#L46-L48) | How many working days from a to b (negative if b is earlier). |
| [`add_workdays()`](ajaxos/services/cpm.py#L51-L53) | The date n working days after (or before) a date, skipping weekends and holidays. |
| [`Task`](ajaxos/services/cpm.py#L59-L67) | One activity as the engine sees it. |
| [`Link`](ajaxos/services/cpm.py#L70-L77) | One logic link between two activities: predecessor, successor, type (finish-to-start, start-to-start, finish-to- finish) and lag in working days. |
| [`TaskResult`](ajaxos/services/cpm.py#L80-L89) | What the CPM maths works out for one activity: early and late start/finish, and total float (how many days it can slip before the finish date moves). |
| [`CPMResult`](ajaxos/services/cpm.py#L92-L100) | The whole schedule's CPM answer: every activity's dates and float, the forecast finish, and the logic problems found (open starts/finishes, out-of-sequence work). |
| [`ScheduleLoopError`](ajaxos/services/cpm.py#L103-L104) | The links go round in a circle (A waits for B waits for A) - no schedule is possible. |
| [`_topological_order()`](ajaxos/services/cpm.py#L110-L130) | Order tasks so every predecessor comes before its successors (Kahn's algorithm). |
| [`compute()`](ajaxos/services/cpm.py#L133-L223) | Run the forward and backward passes. |
| [`recompute_project()`](ajaxos/services/cpm.py#L229-L250) | Load a project's activities and links, run CPM, and save the dates/float back. |

#### ajaxos/services/deliveries.py

| Name | What it does |
| --- | --- |
| [`SiteRules`](ajaxos/services/deliveries.py#L20-L32) | Per-project settings (Granted defaults). |
| [`Booking`](ajaxos/services/deliveries.py#L35-L48) | One delivery request as the rules see it: who, what, which gate, when, how many pallets, the site contact, the activity it feeds and why it's early (if it is). |
| [`_minutes()`](ajaxos/services/deliveries.py#L51-L54) | '07:30' -> 450 minutes after midnight, so time slots can be compared. |
| [`evaluate()`](ajaxos/services/deliveries.py#L57-L137) | Run every check on a booking request. |
| [`evaluate.add()`](ajaxos/services/deliveries.py#L65-L67) | Record one rule's verdict (pass, or a warning/rejection with its reason). |

#### ajaxos/services/demo_cmic.py

| Name | What it does |
| --- | --- |
| [`_month_ends()`](ajaxos/services/demo_cmic.py#L36-L42) | The last n month-ends before today, oldest first (the demo's three months of CMiC exports). |
| [`_sub()`](ajaxos/services/demo_cmic.py#L45-L51) | One SUBJOB_DETAIL entry in BigQuery's JSON layout (positional, see underbilling_report.SUB_FIELDS). |
| [`record()`](ajaxos/services/demo_cmic.py#L54-L83) | One job row of the export, with sub-jobs that add up to it (rule E6). |
| [`build()`](ajaxos/services/demo_cmic.py#L86-L144) | Make fictional CMiC month-end exports for the demo: the demo projects plus made-up jobs, with a few planted data errors so the checks have something to catch. Same every time (fixed random seed). |
| [`ensure_demo_cmic()`](ajaxos/services/demo_cmic.py#L147-L156) | Load the demo exports once, if no CMiC export has ever been loaded. Returns True when it did. |

#### ajaxos/services/scorecard.py

| Name | What it does |
| --- | --- |
| [`ensure_items()`](ajaxos/services/scorecard.py#L55-L60) | Load the default checklist the first time the scorecard is used. |
| [`month_bounds()`](ajaxos/services/scorecard.py#L63-L66) | The first and last day of a month like '2026-12'. |
| [`due_date()`](ajaxos/services/scorecard.py#L69-L72) | SC-1. |
| [`status()`](ajaxos/services/scorecard.py#L75-L79) | SC-2. |
| [`stats()`](ajaxos/services/scorecard.py#L82-L87) | SC-3, for any list of item rows (one category, one project, ...). |
| [`evidence()`](ajaxos/services/scorecard.py#L90-L103) | What AjaxOS itself saw that month, to back up an item (shown as a hint, never auto-checked). |

#### ajaxos/services/seed.py

| Name | What it does |
| --- | --- |
| [`demo_emails()`](ajaxos/services/seed.py#L58-L61) | Every address a demo account has ever had (today's and the legacy ones): the test for 'is this a demo person?'. |
| [`move_demo_emails()`](ajaxos/services/seed.py#L64-L75) | Rename demo accounts still on the legacy domain to DEMO_EMAIL_DOMAIN. Returns how many it renamed. |
| [`ProjectSpec`](ajaxos/services/seed.py#L130-L151) | The recipe for one fictional demo project: number, name, client, sector, address, stage, value, start date and how far along it is. |
| [`T`](ajaxos/services/seed.py#L170-L179) | One activity in the demo schedule template: key, name, WBS area, duration, trade and the activities it follows. |
| [`schedule_template()`](ajaxos/services/seed.py#L182-L251) | A typical mid-rise build, sequenced the way a scheduler would link it. |
| [`_links()`](ajaxos/services/seed.py#L254-L261) | The template's 'follows' lists turned into links (predecessor, successor, type, lag). |
| [`_month_ends()`](ajaxos/services/seed.py#L436-L445) | Every month-end from start's month up to (and including) the last one on/before end. |
| [`_smoothstep()`](ajaxos/services/seed.py#L448-L451) | An S-shaped 0..1 curve - the classic shape of cumulative construction cost. |
| [`_person()`](ajaxos/services/seed.py#L454-L456) | A made-up person's name for demo data. |
| [`_phone()`](ajaxos/services/seed.py#L459-L461) | A made-up 555 phone number for demo data. |
| [`seed_demo()`](ajaxos/services/seed.py#L467-L511) | Fill an EMPTY database with demo data. Returns False (and does nothing) if users already exist. |
| [`_seed_project()`](ajaxos/services/seed.py#L514-L870) | Build one complete demo project: schedule with CPM dates, submittals, RFIs, daily logs, deliveries, inspections, budget, change orders and billing months - all fictional, all consistent with each other. |
| [`_seed_project.act_start()`](ajaxos/services/seed.py#L594-L597) | When a template activity starts (actual if it has started, otherwise planned). |
| [`ensure_demo_guest()`](ajaxos/services/seed.py#L873-L888) | Add the outside-company demo account (and put it on the first project's team) if it isn't there yet. |

#### ajaxos/services/status_report.py

| Name | What it does |
| --- | --- |
| [`_d()`](ajaxos/services/status_report.py#L33-L35) | Dec 01, 2026 -> 'Dec 1, 2026' for sentences people read. |
| [`pct()`](ajaxos/services/status_report.py#L38-L40) | part / whole as a percentage with one decimal (0 when the whole is 0). |
| [`schedule_summary()`](ajaxos/services/status_report.py#L46-L109) | The schedule part of the status report: % complete, forecast finish against contract, critical path, float, what's late and the look-ahead. |
| [`submittal_summary()`](ajaxos/services/status_report.py#L112-L132) | The submittals part of the status report: counts by status, overdue to submit, late back from design, average review time, and the ones that threaten critical work. |
| [`procurement_risk()`](ajaxos/services/status_report.py#L135-L155) | Will this material show up in time for the work it feeds? |
| [`rfi_summary()`](ajaxos/services/status_report.py#L158-L172) | The RFIs part of the status report: open and overdue counts, average days to answer, and cost/schedule impacts. |
| [`field_summary()`](ajaxos/services/status_report.py#L175-L199) | The field part of the status report: manpower over the last 30 days, logs filed, deliveries and inspections. |
| [`financial_summary()`](ajaxos/services/status_report.py#L202-L242) | The money part of the status report: budget (original, revised, projected), change orders, billing and cash, and underbilling with the same formulas as the Underbilling tool. |
| [`_job_input()`](ajaxos/services/status_report.py#L245-L254) | One billing month turned into the underbilling engine's input for this project. |
| [`run_checks()`](ajaxos/services/status_report.py#L260-L311) | Each check: id, what it tests, pass/fail, the evidence, and which systems it compares. |
| [`run_checks.add()`](ajaxos/services/status_report.py#L264-L267) | Record one validation check: its id, what it checks, pass/warn/fail, the detail, and which systems it compared. |
| [`health()`](ajaxos/services/status_report.py#L317-L333) | Plain-language traffic light for the cover page. |
| [`sources_status()`](ajaxos/services/status_report.py#L336-L342) | When each source system (P6, Procore, CMiC) last synced successfully, and whether it's live or demo. |
| [`build_report()`](ajaxos/services/status_report.py#L345-L370) | The whole status report for a project: schedule, submittals, RFIs, field and money summaries, the cross-system validation checks, and an overall health verdict. |

#### ajaxos/services/submittal_health.py

| Name | What it does |
| --- | --- |
| [`as_date()`](ajaxos/services/submittal_health.py#L65-L74) | A date from a date, a datetime or 'YYYY-MM-DD' text (anything else counts as missing). |
| [`as_days()`](ajaxos/services/submittal_health.py#L77-L84) | A whole number of days; blank means `default`, negatives count as 0. |
| [`submittal_closed()`](ajaxos/services/submittal_health.py#L87-L92) | Does this submittal status mean it's done (approved, no exceptions, closed)? 'Not approved' doesn't count. |
| [`rfi_closed()`](ajaxos/services/submittal_health.py#L95-L98) | Does this RFI status mean it's done (closed, answered, resolved)? |
| [`is_critical()`](ajaxos/services/submittal_health.py#L101-L103) | Read 'is this activity critical?' from whatever a spreadsheet says (yes, true, 1, critical, y). |
| [`analyze()`](ajaxos/services/submittal_health.py#L109-L185) | Run SRH-1..6 and HI-1 over plain rows (see FIELDS). Returns the report the tool shows. |
| [`analyze.flag()`](ajaxos/services/submittal_health.py#L117-L127) | Record one problem item: which rule, how bad, what it is, the work it threatens, when that work needs it and how many days are left. |
| [`rows_from_records()`](ajaxos/services/submittal_health.py#L191-L205) | AjaxOS records (Procore + P6) -> the plain rows `analyze` reads. |
| [`default_sources()`](ajaxos/services/submittal_health.py#L208-L210) | SRH-7: for each list, "live" when its system is connected (or demo data stands in), otherwise "list". |
| [`source_label()`](ajaxos/services/submittal_health.py#L213-L220) | A short name for a choice of sources, saved with each review: "live", "lists", or e.g. "schedule:live,submittals:list,rfis:list" when they're mixed. |
| [`rows_from_imports()`](ajaxos/services/submittal_health.py#L223-L229) | Imported CSV rows -> the plain rows `analyze` reads. Without an imported schedule, the submittals and RFIs link to the project's live (P6) schedule by activity ID instead. |
| [`_header()`](ajaxos/services/submittal_health.py#L235-L237) | A column name made comparable: 'Ball In Court' and 'ball-in-court' both become 'ball_in_court'. |
| [`_cell()`](ajaxos/services/submittal_health.py#L240-L250) | One cell as plain text: numbers and dates written out, blanks empty, long text cut at MAX_FIELD_CHARS. |
| [`clean_rows()`](ajaxos/services/submittal_health.py#L253-L281) | Rows from anywhere (a CSV file, a JSON push from another system, a form) -> the plain rows `analyze` reads. |
| [`parse_csv()`](ajaxos/services/submittal_health.py#L284-L302) | Read one exported log. Headers are matched loosely ('Ball In Court' = ball_in_court); the ID column is required and IDs must be unique. Raises ValueError with a plain message. |

#### ajaxos/services/underbilling.py

| Name | What it does |
| --- | --- |
| [`money()`](ajaxos/services/underbilling.py#L33-L38) | $1,234.56 (or -$1,234.56). One formatter so every worked sentence reads the same. |
| [`JobInput`](ajaxos/services/underbilling.py#L41-L58) | One job's month-end figures (what CMiC / the BGI export provides). |
| [`Figure`](ajaxos/services/underbilling.py#L61-L69) | One worked-out number: its rule id, a plain label, the formula in words, the formula with the real numbers in, and the result. |
| [`JobResult`](ajaxos/services/underbilling.py#L72-L81) | One job's underbilling result: its input, every worked figure by rule id, and any warnings. |
| [`JobResult.value()`](ajaxos/services/underbilling.py#L79-L81) | The value of one rule's figure, e.g. result.value('E1'). |
| [`evaluate_job()`](ajaxos/services/underbilling.py#L84-L111) | Apply E1-E7 and the P1/P2 plausibility checks to one job. |

#### ajaxos/services/underbilling_report.py

| Name | What it does |
| --- | --- |
| [`ReportError`](ajaxos/services/underbilling_report.py#L61-L62) | The input can't be used; the message says what's wrong in plain words. |
| [`cents()`](ajaxos/services/underbilling_report.py#L68-L87) | Whole cents, rounded exactly like BGI (JavaScript's Math.round of value x 100). |
| [`text()`](ajaxos/services/underbilling_report.py#L90-L92) | Any cell as trimmed text ('' for empty). |
| [`iso_date()`](ajaxos/services/underbilling_report.py#L95-L116) | 'YYYY-MM-DD' from an Excel serial number, a date, or 'YYYY-MM-DD...' / 'M/D/YY(YY)' text. |
| [`dollars()`](ajaxos/services/underbilling_report.py#L119-L121) | Cents to whole dollars, rounded like the printed schedule (JavaScript Math.round). |
| [`categorize()`](ajaxos/services/underbilling_report.py#L156-L169) | Which AP category a sub-job belongs to, from its name (and number for 98/99 and ES). |
| [`Job`](ajaxos/services/underbilling_report.py#L175-L218) | One job from CMiC's month-end export: who and where (BU, PX, region...), every money figure in cents, its sub- jobs, and which data checks (E1-E7, P1-P2) it passes. |
| [`Job.as_dict()`](ajaxos/services/underbilling_report.py#L216-L218) | The job's fields as plain data. |
| [`Export`](ajaxos/services/underbilling_report.py#L221-L229) | One whole month-end export read in: every job, the same jobs by code, any problems reading it, its month-end, and the AP calculation dates seen. |
| [`_sub_entries()`](ajaxos/services/underbilling_report.py#L232-L244) | SUBJOB_DETAIL as a list of value lists, from BigQuery's JSON text or from struct dicts. |
| [`parse_subjobs()`](ajaxos/services/underbilling_report.py#L247-L274) | Read a job's SUBJOB_DETAIL column (BigQuery's JSON list of sub-jobs) into rows with money in cents. Notes a problem instead of crashing if it can't be read. |
| [`_near()`](ajaxos/services/underbilling_report.py#L277-L279) | Are two cent amounts within the 2-cent rounding tolerance the identity checks allow? |
| [`_sum_subs()`](ajaxos/services/underbilling_report.py#L282-L284) | Add up one figure across a job's sub-jobs. |
| [`export_checks()`](ajaxos/services/underbilling_report.py#L287-L302) | E1-E7 (the file's own math) and P1-P2 (can the figure be right) for one job. |
| [`parse_export()`](ajaxos/services/underbilling_report.py#L305-L314) | The export as a header row plus one row per job (an .xlsx sheet or a CSV). |
| [`parse_records()`](ajaxos/services/underbilling_report.py#L317-L358) | The export as one dict per job (rows straight from BigQuery, or parsed spreadsheet rows). |
| [`_int()`](ajaxos/services/underbilling_report.py#L361-L367) | A number rounded half-up to a whole number, exactly the way BGI's JavaScript does (so both give identical cents). |
| [`ap_by_category()`](ajaxos/services/underbilling_report.py#L370-L393) | AP paid and outstanding per category; the four requested categories always show. |
| [`_whole_dollars()`](ajaxos/services/underbilling_report.py#L416-L426) | Read a whole-dollar amount from the issued schedule's text ('$1,234', '(1,234)' for negatives, '-' for zero). |
| [`parse_schedule()`](ajaxos/services/underbilling_report.py#L429-L469) | The CFO's issued month-end schedule (BGI's schedule CSV layout). |
| [`schedule_from_exports()`](ajaxos/services/underbilling_report.py#L472-L502) | Build the schedule by rule (S1, S2, S4) from this month's export - and last month's, when stored (S5). |
| [`_add()`](ajaxos/services/underbilling_report.py#L505-L507) | Add two lists of numbers position by position. |
| [`build_report()`](ajaxos/services/underbilling_report.py#L510-L564) | Sections, totals, change, rank and every check, for a schedule (issued or built) and the export. |
| [`summarize_checks()`](ajaxos/services/underbilling_report.py#L567-L588) | The Data check page: each rule, how many rows it held on, and a few that failed. |
| [`worked()`](ajaxos/services/underbilling_report.py#L591-L616) | Every formula for one job with the numbers filled in, and whether the file agreed. |
| [`worked.m()`](ajaxos/services/underbilling_report.py#L593-L595) | Cents shown as money with two decimals for the worked formulas ('$1,234.56', '-$7.00'). |

#### ajaxos/services/xlsx.py

| Name | What it does |
| --- | --- |
| [`XlsxError`](ajaxos/services/xlsx.py#L26-L27) | The file isn't a workbook we can read; the message says what to do. |
| [`_local()`](ajaxos/services/xlsx.py#L30-L32) | An XML tag without its namespace ('{...}row' -> 'row'). |
| [`_unescape_x()`](ajaxos/services/xlsx.py#L35-L37) | Excel writes some characters as _x000D_; turn them back into the character. |
| [`_text_of()`](ajaxos/services/xlsx.py#L40-L42) | All the <t> text inside an element (shared strings can be split into rich-text runs). |
| [`_col_index()`](ajaxos/services/xlsx.py#L45-L52) | A cell reference's column as a number ('C7' -> 2, 'AA1' -> 26). |
| [`read_workbook()`](ajaxos/services/xlsx.py#L55-L133) | {'sheet_name', 'sheet_names', 'rows'} for the preferred sheet (or the first one). |
| [`read_workbook.xml()`](ajaxos/services/xlsx.py#L69-L71) | Read one part of the .xlsx (it's a zip of XML files), or None if it isn't there. |
| [`_styles_xml()`](ajaxos/services/xlsx.py#L142-L169) | The workbook's styles part: the number formats used (money, dates, percentages) and bold headers. |
| [`_col_name()`](ajaxos/services/xlsx.py#L172-L179) | A column number as letters (0 -> 'A', 26 -> 'AA'). |
| [`_serial()`](ajaxos/services/xlsx.py#L182-L184) | A date as Excel's day number (days since 30 Dec 1899). |
| [`_cell()`](ajaxos/services/xlsx.py#L187-L203) | One cell's XML: numbers, dates, true/false or text, with the right format. |
| [`write_workbook()`](ajaxos/services/xlsx.py#L206-L264) | Build an .xlsx. Each sheet: {name, rows: [[...]], formats: [fmt per column], widths: [...], bold_rows: {row indexes}}. Row 0 is the header: bold, frozen, with a filter. |

#### ajaxos/static/js/app.js

| Name | What it does |
| --- | --- |
| [`boot()`](ajaxos/static/js/app.js#L58-L83) | Start the website: hook up the Under Construction buttons and the 'signed out' signal, load who you are, then draw the page for the current address (or the sign-in screen). |
| [`showLogin()`](ajaxos/static/js/app.js#L86-L94) | Show the sign-in screen; once someone signs in, load their session and go to their start page. |
| [`route()`](ajaxos/static/js/app.js#L100-L135) | Draw the page for the address in the bar (#/p/12/submittals...): check the tool exists and you may open it, load its view module, and hand it the page. |

#### ajaxos/static/js/core/api.js

| Name | What it does |
| --- | --- |
| [`ApiError`](ajaxos/static/js/core/api.js#L10-L13) | An error from the server, carrying its HTTP status (401 not signed in, 403 not allowed, 404 not found...). |
| [`ApiError.constructor()`](ajaxos/static/js/core/api.js#L12) | Keep the server's message and status together. |
| [`request()`](ajaxos/static/js/core/api.js#L19-L44) | Send one request to the AjaxOS API with the X-AjaxOS safety header and your session cookie, and return its JSON - or throw an ApiError with the server's own message. |
| [`previewRequest()`](ajaxos/static/js/core/api.js#L50-L60) | The browser-preview version of a request: hand it straight to the Python app running inside this page instead of over the network. |

#### ajaxos/static/js/core/dom.js

| Name | What it does |
| --- | --- |
| [`Safe`](ajaxos/static/js/core/dom.js#L11-L16) | A wrapper meaning 'this HTML is already safe, don't escape it again' (made only by raw() and html``). |
| [`Safe.constructor()`](ajaxos/static/js/core/dom.js#L13) | Hold the safe HTML text. |
| [`Safe.toString()`](ajaxos/static/js/core/dom.js#L15) | Give back the HTML text when the page needs it. |
| [`esc()`](ajaxos/static/js/core/dom.js#L20) | Make text harmless inside HTML: & < > " ' become their HTML codes, so typed text can never become code. |
| [`raw()`](ajaxos/static/js/core/dom.js#L23) | Mark a string as already-safe HTML (only for HTML we wrote ourselves). |
| [`part()`](ajaxos/static/js/core/dom.js#L26-L31) | How html`` treats each ${value}: safe HTML as is, lists joined, nothing for null/false, and everything else escaped. |
| [`html()`](ajaxos/static/js/core/dom.js#L34-L38) | Tagged template: html`<b>${name}</b>` -> safe HTML. |
| [`mount()`](ajaxos/static/js/core/dom.js#L41) | Replace an element's contents with safe HTML. |
| [`$()`](ajaxos/static/js/core/dom.js#L44) | Find the first element matching a CSS selector (shorthand for querySelector). |
| [`$$()`](ajaxos/static/js/core/dom.js#L46) | Find every element matching a CSS selector, as a list. |
| [`el()`](ajaxos/static/js/core/dom.js#L49-L53) | Build one element from an HTML string. |
| [`on()`](ajaxos/static/js/core/dom.js#L56-L63) | Event delegation: run `fn` when an element matching `selector` inside `root` gets `type`. |
| [`debounce()`](ajaxos/static/js/core/dom.js#L66-L69) | Wait until calls stop for a moment before running fn - e.g. search only after you pause typing. |
| [`money()`](ajaxos/static/js/core/dom.js#L80) | $1,234,567 (whole dollars) from cents. |
| [`money2()`](ajaxos/static/js/core/dom.js#L82) | $1,234,567.89 from cents. |
| [`moneyShort()`](ajaxos/static/js/core/dom.js#L84-L91) | $48.6M / $512K - short form for big numbers on cards. |
| [`num()`](ajaxos/static/js/core/dom.js#L93) | A whole number with thousands separators ('—' when there's no value). |
| [`pct()`](ajaxos/static/js/core/dom.js#L95) | A percentage with the given decimals ('—' when there's no value). |
| [`signed()`](ajaxos/static/js/core/dom.js#L97) | A number with a + in front when it's positive (for changes). |
| [`parseDate()`](ajaxos/static/js/core/dom.js#L100-L105) | Parse 'YYYY-MM-DD' as a LOCAL date (new Date('2026-12-01') would be UTC midnight - the day before in Florida). |
| [`iso()`](ajaxos/static/js/core/dom.js#L107-L110) | A date as 'YYYY-MM-DD'. |
| [`todayIso()`](ajaxos/static/js/core/dom.js#L112) | Today's date as 'YYYY-MM-DD' (in your own time zone). |
| [`addDays()`](ajaxos/static/js/core/dom.js#L114) | A date n calendar days later (or earlier, for negative n). |
| [`daysBetween()`](ajaxos/static/js/core/dom.js#L116) | How many calendar days from date a to date b. |
| [`date()`](ajaxos/static/js/core/dom.js#L125-L129) | "Dec 1" (adds the year when it isn't this year). |
| [`dateP6()`](ajaxos/static/js/core/dom.js#L131-L135) | "06-May-27" - the compact style schedulers know from P6, used in dense grids. |
| [`dateLong()`](ajaxos/static/js/core/dom.js#L137) | 'Nov 30, 2026' ('—' when there's no date). |
| [`dateFull()`](ajaxos/static/js/core/dom.js#L139) | 'Monday, November 30, 2026'. |
| [`dow()`](ajaxos/static/js/core/dom.js#L141) | The day of the week, short ('Mon'). |
| [`monthLabel()`](ajaxos/static/js/core/dom.js#L143) | 'November 2026'. |
| [`timeAgo()`](ajaxos/static/js/core/dom.js#L145-L151) | 'just now', '5 min ago', '3 h ago', or the date for anything older than a day. |
| [`relDays()`](ajaxos/static/js/core/dom.js#L153-L159) | "in 3 days" / "2 days ago" / "today" relative to today. |

#### ajaxos/static/js/core/router.js

| Name | What it does |
| --- | --- |
| [`parseRoute()`](ajaxos/static/js/core/router.js#L17-L25) | Read the address after # into {name, pid, tool, query}: e.g. '#/p/12/rfis?id=4' -> project 12, tool rfis, query id=4. |
| [`go()`](ajaxos/static/js/core/router.js#L28-L31) | Go to an address in the app (and redraw even if you're already there). |
| [`setQuery()`](ajaxos/static/js/core/router.js#L34-L41) | Change only the ?query part (e.g. which item is open) without redrawing the page. |
| [`projectLink()`](ajaxos/static/js/core/router.js#L44) | The address of a tool inside a project, e.g. projectLink(12, 'rfis') -> '#/p/12/rfis'. |
| [`companyLink()`](ajaxos/static/js/core/router.js#L46) | The address of a company-wide tool, e.g. '#/c/underbilling'. |

#### ajaxos/static/js/core/store.js

| Name | What it does |
| --- | --- |
| [`listen()`](ajaxos/static/js/core/store.js#L25) | Run fn whenever a named event happens ('projects', 'prefs'...). Returns a function that stops listening. |
| [`emit()`](ajaxos/static/js/core/store.js#L27) | Announce a named event to everyone listening. |
| [`loadSession()`](ajaxos/static/js/core/store.js#L33-L41) | After sign-in, fetch everything the site needs once: who you are, app facts, your tools menu, your projects and your saved preferences. |
| [`refreshProjects()`](ajaxos/static/js/core/store.js#L44-L47) | Re-fetch your project list (after a change) and tell anyone showing it. |
| [`project()`](ajaxos/static/js/core/store.js#L50) | One of your projects by id (from the list loaded at sign-in). |
| [`tool()`](ajaxos/static/js/core/store.js#L52) | One tool from the menu by id, including your permission on it. |
| [`can()`](ajaxos/static/js/core/store.js#L54-L57) | May you do this (read/write/admin) on this tool? Used to hide buttons you can't use - the server checks again anyway. |
| [`getPref()`](ajaxos/static/js/core/store.js#L62-L64) | One of your saved preferences, or the fallback if you haven't set it. |
| [`setPref()`](ajaxos/static/js/core/store.js#L69-L74) | Save a preference: it changes on screen at once and is sent to the server a moment later (so dragging doesn't send a request per pixel). |
| [`clearPref()`](ajaxos/static/js/core/store.js#L76-L79) | Forget a preference (back to the default) here and on the server. |
| [`applyLookPrefs()`](ajaxos/static/js/core/store.js#L82-L87) | Theme and density live on <html> so the CSS tokens switch everywhere at once. |

#### ajaxos/static/js/shell/page.js

| Name | What it does |
| --- | --- |
| [`pageHead()`](ajaxos/static/js/shell/page.js#L22-L36) | ctx: the page context from app.js (has .project and .toolId). opts: { title, actions: safe html, sub: safe html, crumbs: [[label, href]] } |
| [`howItWorks()`](ajaxos/static/js/shell/page.js#L39-L42) | The small book button on every page header that opens this tool's chapter of the CheatSheet. |
| [`tabs()`](ajaxos/static/js/shell/page.js#L45-L48) | Tabs: [{ id, label, count }] -> safe html. The page listens for clicks on [data-tab]. |
| [`loading()`](ajaxos/static/js/shell/page.js#L51-L53) | A 'Loading...' spinner page while a tool fetches its data. |
| [`noProjects()`](ajaxos/static/js/shell/page.js#L56-L59) | The page for a project tool when there are no projects to open it on (a new live site, or not on a team yet). |
| [`errorBox()`](ajaxos/static/js/shell/page.js#L62-L66) | A friendly 'This page couldn't load' box with the reason and a Reload button. |
| [`noAccess()`](ajaxos/static/js/shell/page.js#L69-L76) | Shown instead of a tool the person's role can't open (a lock, not an error). |
| [`statusPill()`](ajaxos/static/js/shell/page.js#L86-L89) | A coloured status label: green for done/approved, amber for waiting, red for overdue/rejected (or the tone you pass). |
| [`ucButton()`](ajaxos/static/js/shell/page.js#L92-L94) | Small "Under construction" button that matches real buttons. |

#### ajaxos/static/js/shell/shell.js

| Name | What it does |
| --- | --- |
| [`pins()`](ajaxos/static/js/shell/shell.js#L36) | The tools pinned to your side rail (your own choice, or the default for your role). |
| [`sourceLabel()`](ajaxos/static/js/shell/shell.js#L38) | A data source's display name ('p6' -> 'Primavera P6'). |
| [`currentPid()`](ajaxos/static/js/shell/shell.js#L41-L46) | The project to use when someone opens a project tool from a company page. |
| [`toolHref()`](ajaxos/static/js/shell/shell.js#L49-L51) | Where a tool lives: a project address or a company address. |
| [`waitingNote()`](ajaxos/static/js/shell/shell.js#L54-L56) | The hazard-tape sentence for a tool that isn't on: what it's waiting for (live site), or that it isn't built yet. |
| [`openTool()`](ajaxos/static/js/shell/shell.js#L59-L74) | Open a tool - or show the hazard tape if it's not on yet, explain a lock, or say there are no projects yet. |
| [`noProjectsText()`](ajaxos/static/js/shell/shell.js#L77-L84) | What to say when someone opens a project tool but has no projects (a new live site, or not on any team yet). |
| [`addProjectDialog()`](ajaxos/static/js/shell/shell.js#L87-L106) | Admins: add a project by hand (job number, name, client, place, stage), then open its home page. |
| [`buildShell()`](ajaxos/static/js/shell/shell.js#L109-L146) | build |
| [`updateShell()`](ajaxos/static/js/shell/shell.js#L149-L157) | Called on every route change: update labels and the active rail item. |
| [`renderRail()`](ajaxos/static/js/shell/shell.js#L160-L199) | rail |
| [`companyMenu()`](ajaxos/static/js/shell/shell.js#L202-L209) | menus |
| [`projectMenu()`](ajaxos/static/js/shell/shell.js#L212-L243) | The project switcher drop-down: search your projects and jump to the same tool on another one. |
| [`switchProject()`](ajaxos/static/js/shell/shell.js#L246-L250) | Keep the same tool when switching projects (Procore does this too). |
| [`healthDot()`](ajaxos/static/js/shell/shell.js#L253) | The coloured dot for a project's health: green on track, amber at risk, red behind. |
| [`toolMenu()`](ajaxos/static/js/shell/shell.js#L256-L298) | The Tools drop-down: every tool by group, with live ones first and an option to show the ones you can't open. |
| [`userMenu()`](ajaxos/static/js/shell/shell.js#L301-L313) | Your account menu: your name and role, dark/light theme, compact or comfortable rows, reset pinned tools, and sign out. |
| [`resetPreview()`](ajaxos/static/js/shell/shell.js#L316-L321) | Browser preview only: wipe this browser's copy of the demo database and start over. |
| [`helpMenu()`](ajaxos/static/js/shell/shell.js#L324-L332) | The ? menu: the CheatSheet (opened at the chapter for the page you're on) and the future training center. |
| [`demoInfo()`](ajaxos/static/js/shell/shell.js#L335-L355) | Explain what you're looking at: the browser preview (everything runs in this tab) or the server's demo data. |
| [`loadNotifications()`](ajaxos/static/js/shell/shell.js#L360-L366) | Fetch your notifications and update the red count on the bell. |
| [`notesMenu()`](ajaxos/static/js/shell/shell.js#L369-L387) | The notifications drop-down: newest first, click one to open what it's about, or mark all read. |
| [`openPalette()`](ajaxos/static/js/shell/shell.js#L390-L451) | command palette (Ctrl+K) |

#### ajaxos/static/js/ui/charts.js

| Name | What it does |
| --- | --- |
| [`niceMax()`](ajaxos/static/js/ui/charts.js#L18-L23) | Round a chart's top value up to a tidy number (1, 2, 2.5 or 5 times a power of ten) so the gridlines read well. |
| [`responsive()`](ajaxos/static/js/ui/charts.js#L26-L37) | Re-render `draw()` whenever the host's width changes. |
| [`legend()`](ajaxos/static/js/ui/charts.js#L40-L43) | The colour key under a chart (only when it has two or more series). |
| [`tooltip()`](ajaxos/static/js/ui/charts.js#L46-L59) | The small box that follows the mouse over a chart, showing the values under it. |
| [`lineChart()`](ajaxos/static/js/ui/charts.js#L65-L101) | Line chart with a hover crosshair. opts: { labels: [..], series: [{ name, color, values, dashed }], format: v => string, height } |
| [`barChart()`](ajaxos/static/js/ui/charts.js#L107-L146) | Vertical bar chart (one or two series side by side). opts: { labels, series: [{ name, color, values }], format, height, highlight: index } |
| [`segmentBar()`](ajaxos/static/js/ui/charts.js#L149-L154) | One horizontal bar split into parts (e.g. submittals by status), with a legend + counts. |
| [`sparkline()`](ajaxos/static/js/ui/charts.js#L157-L162) | A tiny trend line for KPI tiles. Returns an SVG string. |

#### ajaxos/static/js/ui/dnd.js

| Name | What it does |
| --- | --- |
| [`sortable()`](ajaxos/static/js/ui/dnd.js#L16-L87) | Let people drag items in a list (or grid) into a new order with the mouse, finger or keyboard, then call onEnd with the new order so it can be saved. |
| [`sortable.swallow()`](ajaxos/static/js/ui/dnd.js#L68) | Swallow the click that follows a drag so the item isn't "opened" by accident. |

#### ajaxos/static/js/ui/form.js

| Name | What it does |
| --- | --- |
| [`fieldHtml()`](ajaxos/static/js/ui/form.js#L18-L30) | Draw one form field from a description: text, number, date, select, textarea or checkbox, with its label and hint. |
| [`readForm()`](ajaxos/static/js/ui/form.js#L33-L41) | Read a form's values; numbers become numbers, empty strings are left out. |
| [`formModal()`](ajaxos/static/js/ui/form.js#L47-L63) | Open a dialog with a form built from a list of field descriptions; on Save it checks required fields, hands the values to onSubmit and shows any error. |

#### ajaxos/static/js/ui/overlay.js

| Name | What it does |
| --- | --- |
| [`openModal()`](ajaxos/static/js/ui/overlay.js#L25-L60) | Open a dialog. `body` may be safe HTML or an element. `actions`: [{ label, kind: 'primary'/'ghost'/'danger', onClick(close) }]. Return false from onClick to keep it open. Returns { root, close }. |
| [`underConstruction()`](ajaxos/static/js/ui/overlay.js#L63-L77) | The hazard-tape popup for anything not built yet. |
| [`confirmDialog()`](ajaxos/static/js/ui/overlay.js#L80-L92) | Ask a yes/no question. Resolves true/false. |
| [`openDrawer()`](ajaxos/static/js/ui/overlay.js#L106-L132) | Slide a details panel in from the right. Returns { root, body, close, setBody }. |
| [`closeDrawer()`](ajaxos/static/js/ui/overlay.js#L134) | Close the side drawer if one is open. |
| [`printPage()`](ajaxos/static/js/ui/overlay.js#L139-L145) | Open the print dialog - or explain why not, where the page is embedded somewhere that blocks it. |
| [`downloadFile()`](ajaxos/static/js/ui/overlay.js#L148-L156) | Hand the person a file the page made (a CSV export or template, or bytes such as an .xlsx) as a download. |
| [`fromBase64()`](ajaxos/static/js/ui/overlay.js#L159-L164) | base64 text -> bytes (files the server sends inside JSON). |
| [`fileToBase64()`](ajaxos/static/js/ui/overlay.js#L167-L172) | A File -> base64 text, for sending an upload inside JSON (works in the preview too). |
| [`toCsv()`](ajaxos/static/js/ui/overlay.js#L175-L178) | Rows -> CSV text (every cell quoted, Excel-friendly byte-order mark first). |
| [`toast()`](ajaxos/static/js/ui/overlay.js#L184-L190) | A short message that pops up at the bottom and fades away ('Saved', or an error in red). |
| [`closePopover()`](ajaxos/static/js/ui/overlay.js#L197-L205) | Close whichever popover is open. Returns true if one was. |
| [`popover()`](ajaxos/static/js/ui/overlay.js#L211-L237) | Show a dropdown under `anchor`. `content` is safe HTML / an element, or a function(popEl, close) that fills it. Clicking the same anchor again closes it. |
| [`menu()`](ajaxos/static/js/ui/overlay.js#L240-L251) | Convenience: a simple menu of items [{label, icon, onClick, kbd, sep}] |

#### ajaxos/static/js/ui/table.js

| Name | What it does |
| --- | --- |
| [`DataTable`](ajaxos/static/js/ui/table.js#L31-L240) | The table every register uses: search, filters, group-by, sortable headers, a column chooser with drag-to-reorder, and your choices remembered per person. |
| [`DataTable.constructor()`](ajaxos/static/js/ui/table.js#L33-L48) | Set up the table from its options, restoring this person's saved column order, hidden columns, sort and grouping. |
| [`DataTable.save()`](ajaxos/static/js/ui/table.js#L51-L53) | saved per-person choices |
| [`DataTable.col()`](ajaxos/static/js/ui/table.js#L56) | The column description with this key. |
| [`DataTable.visibleCols()`](ajaxos/static/js/ui/table.js#L58) | The columns to draw, in this person's order, minus the hidden ones. |
| [`DataTable.val()`](ajaxos/static/js/ui/table.js#L60) | A cell's value for sorting, searching and filtering (the column's value() if it has one). |
| [`DataTable.setRows()`](ajaxos/static/js/ui/table.js#L63) | Swap in new rows and redraw the body. |
| [`DataTable.select()`](ajaxos/static/js/ui/table.js#L65) | Highlight one row (e.g. the one whose drawer is open). |
| [`DataTable.build()`](ajaxos/static/js/ui/table.js#L68-L108) | the frame: toolbar + table + footer |
| [`DataTable.render()`](ajaxos/static/js/ui/table.js#L111) | Redraw the header and the rows. |
| [`DataTable.renderHead()`](ajaxos/static/js/ui/table.js#L114-L121) | Draw the header row, with an arrow on the sorted column. |
| [`DataTable.visibleRows()`](ajaxos/static/js/ui/table.js#L124-L146) | Rows after search + filters + sort. |
| [`DataTable.renderBody()`](ajaxos/static/js/ui/table.js#L152-L173) | Draw the rows that pass the search and filters, sorted, optionally grouped, plus the totals row and the 'n of m items' count. |
| [`DataTable.renderChips()`](ajaxos/static/js/ui/table.js#L176-L185) | Show each active filter as a chip with an x to remove it. |
| [`DataTable.filterMenu()`](ajaxos/static/js/ui/table.js#L188-L209) | The Filters pop-up: a tick list of values for each filterable column. |
| [`DataTable.columnMenu()`](ajaxos/static/js/ui/table.js#L212-L239) | The Columns pop-up: tick columns on or off and drag them into your own order (saved for you). |

#### ajaxos/static/js/views/admin.js

| Name | What it does |
| --- | --- |
| [`renderIntegrations()`](ajaxos/static/js/views/admin.js#L32-L81) | The Integrations page: each outside system's status, its last sync runs, Test and Sync buttons, and the BigQuery panel. |
| [`bigQueryPanel()`](ajaxos/static/js/views/admin.js#L84-L120) | The BigQuery panel: its settings, the four read-only locks and whether each passed, and buttons to browse the CMiC tables. |
| [`browseTables()`](ajaxos/static/js/views/admin.js#L123-L139) | A drawer listing the CMiC dataset's tables (names and sizes only). |
| [`openTable()`](ajaxos/static/js/views/admin.js#L142-L165) | A drawer with one table's columns and which AjaxOS field each feeds, plus a 20-row preview button (audited). |
| [`renderUsers()`](ajaxos/static/js/views/admin.js#L171-L279) | The Users & Permissions page: everyone's role and CMiC access (admins can change both), the role-by-tool grid, and the audit trail. |
| [`renderUsers.showCode()`](ajaxos/static/js/views/admin.js#L209-L218) | Show a setup code once, with a copy button and what to tell the person. AjaxOS keeps no copy of the code. |
| [`renderUsers.upsert()`](ajaxos/static/js/views/admin.js#L220-L224) | Put a changed or new person into the table without reloading the page. |

#### ajaxos/static/js/views/ahj.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/ahj.js#L23-L64) | The AHJ Portals page: every building department with its inspection-scheduling portal link, editable by people who can manage inspections. |
| [`render.redraw()`](ajaxos/static/js/views/ahj.js#L62) | Listen on the page element (re-created on each draw), never on #main, which outlives this page. |

#### ajaxos/static/js/views/cheatsheet.js

| Name | What it does |
| --- | --- |
| [`loadSheet()`](ajaxos/static/js/views/cheatsheet.js#L32-L39) | Load the CheatSheet's chapters, file summaries and function index (once per visit to the site). |
| [`fileText()`](ajaxos/static/js/views/cheatsheet.js#L42-L50) | The text of one source file: website files straight from static/, everything else from the guarded code viewer API. |
| [`github()`](ajaxos/static/js/views/cheatsheet.js#L53) | A file's address on GitHub, at the given lines. |
| [`inl()`](ajaxos/static/js/views/cheatsheet.js#L58-L73) | Inline pieces (text, bold, code, links) -> safe HTML. Code links carry data-code="path:from-to". |
| [`block()`](ajaxos/static/js/views/cheatsheet.js#L76-L94) | One block of a chapter (heading, paragraph, list, table, note, code sample) -> safe HTML. |
| [`generated()`](ajaxos/static/js/views/cheatsheet.js#L97-L115) | The "Every file" and "Every function" chapters, drawn from the generated index rather than written by hand. |
| [`colour()`](ajaxos/static/js/views/cheatsheet.js#L133-L160) | A file's text -> one safe HTML string per line, coloured by language (comments stand out: they're the ELI5 notes). |
| [`render()`](ajaxos/static/js/views/cheatsheet.js#L168-L471) | Draw the CheatSheet: contents on the left, the chapters in the middle, the code side on the right (opened by clicking a code word), then wire up search, stepping, resizing and the keys. |
| [`render.showCode()`](ajaxos/static/js/views/cheatsheet.js#L234-L281) | Open the code side at `ref` ('path:from-to'), lighting up those lines and showing that function's own explanation. |
| [`render.stepLabel()`](ajaxos/static/js/views/cheatsheet.js#L284-L293) | "3 of 41 · Submittals" under the arrows: where the open link sits among all code links, and its section. |
| [`render.sectionOf()`](ajaxos/static/js/views/cheatsheet.js#L296-L303) | The title of the heading a link sits under. |
| [`render.step()`](ajaxos/static/js/views/cheatsheet.js#L306-L313) | Open the next (+1) or previous (-1) code link, keeping it in view on the reading side. |
| [`render.keepInPlace()`](ajaxos/static/js/views/cheatsheet.js#L316-L325) | While the code side slides open or shut the text re-flows; keep `el` at the same height on screen so you don't lose your place. |
| [`render.topHeading()`](ajaxos/static/js/views/cheatsheet.js#L328-L331) | The heading at the top of the reading side right now. |
| [`render.closeCode()`](ajaxos/static/js/views/cheatsheet.js#L334-L341) | Close the code side and un-highlight the open link. |
| [`render.goTo()`](ajaxos/static/js/views/cheatsheet.js#L344-L350) | Scroll the reading side to a heading by its anchor. |
| [`render.onKey()`](ajaxos/static/js/views/cheatsheet.js#L447-L452) | Keys: ] next, [ previous, Esc close (not while typing). |

#### ajaxos/static/js/views/cmic_data.js

| Name | What it does |
| --- | --- |
| [`plural()`](ajaxos/static/js/views/cmic_data.js#L47) | '1 job' / '3 jobs'. |
| [`render()`](ajaxos/static/js/views/cmic_data.js#L54-L217) | The CMiC Data page: load a month-end's jobs, draw the dropdowns, totals strip and table, and wire up the follow stars, export and drawer. |
| [`render.shown()`](ajaxos/static/js/views/cmic_data.js#L145-L148) | The rows that pass every dropdown. |
| [`render.apply()`](ajaxos/static/js/views/cmic_data.js#L151-L165) | Redraw the totals strip and the rows for the current dropdowns. |
| [`render.layout()`](ajaxos/static/js/views/cmic_data.js#L167-L175) | Columns, sort and grouping come from the dropdowns; header clicks can still re-sort afterwards. |

#### ajaxos/static/js/views/cmic_job.js

| Name | What it does |
| --- | --- |
| [`showCmicJob()`](ajaxos/static/js/views/cmic_job.js#L20-L50) | Open the drawer for job `code` at month-end `asOf`, reading from `endpoint` (each page has its own guarded route). |

#### ajaxos/static/js/views/cmic_mine.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/cmic_mine.js#L25-L257) | The My CMiC Jobs page: your followed jobs as cards with totals, a picker to add or remove them, and your saved reports. |
| [`render.draw()`](ajaxos/static/js/views/cmic_mine.js#L32-L89) | Draw the whole page from the latest data, then attach its listeners (the page element is new each time). |
| [`render.saveSelection()`](ajaxos/static/js/views/cmic_mine.js#L94-L102) | Save which jobs you follow, re-fetch the page data and redraw, with a short confirmation. |
| [`render.codeFrom()`](ajaxos/static/js/views/cmic_mine.js#L107-L111) | Turn what was typed or picked in the job box ('25008 — Peachtree...' or a name) into a job code, or null if it matches nothing. |
| [`render.openReport()`](ajaxos/static/js/views/cmic_mine.js#L117-L151) | Open a saved report below the page: summary table, month-by-month trend, and per-job formulas, AP and sub-jobs (whichever sections it has), with Print and Excel. |
| [`render.builder()`](ajaxos/static/js/views/cmic_mine.js#L157-L212) | The New report dialog. It starts from your last report's jobs and sections (or from a report you chose to copy); add or remove jobs, pick sections, then Build. |
| [`render.onKey()`](ajaxos/static/js/views/cmic_mine.js#L215-L218) | Keyboard: Enter in the job box adds it; Enter or Space on a job card opens it. |
| [`render.onClick()`](ajaxos/static/js/views/cmic_mine.js#L223-L256) | Every click on the page: remove a job, open a card, open/download/copy/delete a report, add a job, clear all, new report, close or print the report. |

#### ajaxos/static/js/views/construction.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/construction.js#L16-L33) | The page for a tool that isn't turned on: what it will do, what it's waiting for, and the hazard tape. |

#### ajaxos/static/js/views/daily_log.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/daily_log.js#L26-L186) | The Daily Log page: pick a day, see and edit its weather, manpower, notes and delays, with that day's deliveries, inspections and scheduled work pulled in. |

#### ajaxos/static/js/views/deliveries.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/deliveries.js#L27-L206) | The Deliveries page: a day's gate-by-hour board and list, booking with the delivery rules checked live, and approve/arrived buttons. |
| [`render.openItem()`](ajaxos/static/js/views/deliveries.js#L114-L143) | A delivery's drawer: its details, the rule checks and status buttons. |

#### ajaxos/static/js/views/directory.js

| Name | What it does |
| --- | --- |
| [`companyDrawer()`](ajaxos/static/js/views/directory.js#L18-L26) | A company's drawer: kind, trade, phone, email and its people. |
| [`renderProject()`](ajaxos/static/js/views/directory.js#L39-L48) | A project's Directory: the team and the companies working on it. |
| [`renderCompany()`](ajaxos/static/js/views/directory.js#L51-L58) | The Company Directory: every subcontractor, supplier and design firm. |

#### ajaxos/static/js/views/financials.js

| Name | What it does |
| --- | --- |
| [`sum()`](ajaxos/static/js/views/financials.js#L22) | Add up one column across rows. |
| [`renderBudget()`](ajaxos/static/js/views/financials.js#L25-L65) | budget |
| [`renderChangeOrders()`](ajaxos/static/js/views/financials.js#L68-L96) | change orders |
| [`renderBilling()`](ajaxos/static/js/views/financials.js#L99-L146) | billing & cash |
| [`showFormulas()`](ajaxos/static/js/views/financials.js#L149-L159) | The "How it was calculated" panel: each rule with the real numbers filled in. |

#### ajaxos/static/js/views/home.js

| Name | What it does |
| --- | --- |
| [`metaLine()`](ajaxos/static/js/views/home.js#L215-L218) | One line of the banner's details with separators, skipping blanks (a project added by hand may have few). |
| [`waits()`](ajaxos/static/js/views/home.js#L224-L228) | On a live site: what a tool is waiting for ("Waits for Primavera P6 or Outbuild"), or '' when it's on. |
| [`empty()`](ajaxos/static/js/views/home.js#L231-L233) | A small 'nothing here' message with an icon, for an empty widget. |
| [`render()`](ajaxos/static/js/views/home.js#L236-L387) | page |
| [`render.heroStats()`](ajaxos/static/js/views/home.js#L294-L311) | The banner figures. Each comes from a system (schedule from P6, money from CMiC, checks from all of them); on a live site one whose system isn't connected shows a dash and what it waits for, never a zero that looks real. |

#### ajaxos/static/js/views/inspections.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/inspections.js#L23-L141) | The Inspections page: a project's inspections with their status and AHJ portal link, plus request/schedule/result actions. |

#### ajaxos/static/js/views/login.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/login.js#L24-L116) | The sign-in screen: email and password (or first-time setup with a code), and in demo mode a list of demo people. |
| [`render.setMode()`](ajaxos/static/js/views/login.js#L66-L78) | Switch between signing in and first-time setup: same email box, different fields and wording. |
| [`render.send()`](ajaxos/static/js/views/login.js#L81-L94) | Send the form (or a demo card's details), show the server's message if it says no, and go in if it says yes. |

#### ajaxos/static/js/views/lookahead.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/lookahead.js#L24-L98) | The Look-Ahead page: the activities starting or running in the next 3 or 6 weeks, by week and trade, from the live schedule. |

#### ajaxos/static/js/views/portfolio.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/portfolio.js#L24-L62) | The Portfolio page: every project you can see, as cards or a table, with health, schedule variance and (if you may see money) contract value. |
| [`card()`](ajaxos/static/js/views/portfolio.js#L65-L89) | One project card: banner, health, % complete, finish-date variance and key counts. |
| [`drawTable()`](ajaxos/static/js/views/portfolio.js#L92-L115) | The portfolio as a sortable table instead of cards. |

#### ajaxos/static/js/views/rfis.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/rfis.js#L24-L143) | The RFIs page: the RFI log with filters, a drawer per RFI, and asking or answering an RFI. |
| [`render.openItem()`](ajaxos/static/js/views/rfis.js#L69-L109) | An RFI's drawer: question, answer, impacts, the work it affects, and edit/close buttons. |

#### ajaxos/static/js/views/schedule.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/schedule.js#L36-L336) | The Schedule page: a fast Gantt of the P6/Outbuild schedule with the critical path, float, filters, zoom, progress updates and the CPM recalculate button. |
| [`render.visible()`](ajaxos/static/js/views/schedule.js#L79-L93) | which rows to show |
| [`render.drawGantt()`](ajaxos/static/js/views/schedule.js#L106-L203) | the chart |
| [`render.XE()`](ajaxos/static/js/views/schedule.js#L115) | the END of a day (finish dates are inclusive) |
| [`render.openActivity()`](ajaxos/static/js/views/schedule.js#L214-L299) | details drawer |

#### ajaxos/static/js/views/scorecard.js

| Name | What it does |
| --- | --- |
| [`thisMonth()`](ajaxos/static/js/views/scorecard.js#L23) | This month as '2026-12'. |
| [`monthName()`](ajaxos/static/js/views/scorecard.js#L25) | '2026-12' -> 'December 2026'. |
| [`render()`](ajaxos/static/js/views/scorecard.js#L28-L181) | The Monthly Scorecard page: this project's checklist for a month, its score, month-by-month history and the regional view. |
| [`render.drawFrame()`](ajaxos/static/js/views/scorecard.js#L49-L57) | Draw the view buttons and the score strip at the top. |
| [`render.drawItems()`](ajaxos/static/js/views/scorecard.js#L60-L80) | Draw the checklist by category, each item with its due date, status, tick box and note. |
| [`render.drawHistory()`](ajaxos/static/js/views/scorecard.js#L83-L92) | Draw the month-by-month scores for this project. |
| [`render.drawRegional()`](ajaxos/static/js/views/scorecard.js#L95-L107) | Draw every project's score for the month side by side. |
| [`render.reload()`](ajaxos/static/js/views/scorecard.js#L110-L115) | Re-fetch this month's scorecard and redraw. |
| [`render.save()`](ajaxos/static/js/views/scorecard.js#L119-L125) | Save a change to one checklist item and update its row and the score. |
| [`scorecardWidget()`](ajaxos/static/js/views/scorecard.js#L184-L195) | Small version for the Project Home widget. |

#### ajaxos/static/js/views/status_report.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/status_report.js#L29-L153) | The Status Report page: the live report (schedule, submittals, RFIs, field, money and the cross-system checks), saved snapshots, and print. |

#### ajaxos/static/js/views/submittal_health.js

| Name | What it does |
| --- | --- |
| [`label()`](ajaxos/static/js/views/submittal_health.js#L36) | A column name as people read it, in sentence case ('ball_in_court' -> 'Ball in court', 'activity_id' -> 'Activity ID'). |
| [`isDate()`](ajaxos/static/js/views/submittal_health.js#L38) | Is this column a date? (Date columns get a date picker in the form and show as dates in the list.) |
| [`render()`](ajaxos/static/js/views/submittal_health.js#L44-L226) | The Submittal & RFI Health page: open submittals and RFIs ranked by how urgently they threaten the work they feed, with settings, imports, snapshots and trend. |
| [`render.load()`](ajaxos/static/js/views/submittal_health.js#L57-L61) | Fetch the health report with the current settings and list sources. |
| [`render.draw()`](ajaxos/static/js/views/submittal_health.js#L110-L146) | Draw the health score, counts, the issue list and the trend. |
| [`render.drawSources()`](ajaxos/static/js/views/submittal_health.js#L149-L171) | The Data panel: for each list, Live or List (SRH-7), what that means right now, and a button to open the list. |
| [`importDialog()`](ajaxos/static/js/views/submittal_health.js#L229-L261) | The Import dialog: download a CSV template, then load a Procore export instead of AjaxOS's own data. |
| [`sourceName()`](ajaxos/static/js/views/submittal_health.js#L264-L266) | A data source's display name, from the connector list the server sent ('p6' -> 'Primavera P6'). |
| [`listDrawer()`](ajaxos/static/js/views/submittal_health.js#L272-L304) | The list drawer: every row of one of the project's lists, with Add row (a form built from the CSV template's columns), a delete button per row, and Download CSV. `changed` redraws the page after an edit. |
| [`rulesDialog()`](ajaxos/static/js/views/submittal_health.js#L307-L322) | The 'How it's scored' dialog: each rule (SRH-1..6) with its severity in plain words. |

#### ajaxos/static/js/views/submittals.js

| Name | What it does |
| --- | --- |
| [`render()`](ajaxos/static/js/views/submittals.js#L30-L158) | The Submittals page: the register with filters and grouping, a drawer per submittal with its procurement timeline, and new/edit. |
| [`render.openItem()`](ajaxos/static/js/views/submittals.js#L88-L126) | details |
| [`todayIsoPlus()`](ajaxos/static/js/views/submittals.js#L161) | The date n days from today as 'YYYY-MM-DD' (for default dates in the form). |
| [`timeline()`](ajaxos/static/js/views/submittals.js#L164-L190) | The procurement timeline: submit -> review -> lead time -> on site, against the date it's needed. |

#### ajaxos/static/js/views/underbilling.js

| Name | What it does |
| --- | --- |
| [`usd()`](ajaxos/static/js/views/underbilling.js#L23) | the schedule is in whole dollars, like the printed one |
| [`render()`](ajaxos/static/js/views/underbilling.js#L29-L149) | The Underbilling page: the month-end schedule by section with changes, the data check, loading exports, and the Excel download. |
| [`loadDialog()`](ajaxos/static/js/views/underbilling.js#L152-L174) | The 'Load a CMiC month-end export' dialog: pick the .xlsx/.csv and (optionally) its month-end. |
| [`issuedDialog()`](ajaxos/static/js/views/underbilling.js#L177-L193) | The 'Check an issued schedule' dialog: load the CFO's issued report so it's compared with CMiC. |

#### preview/boot.js

| Name | What it does |
| --- | --- |
| [`$()`](preview/boot.js#L23) | Find one element on the loading screen. |
| [`say()`](preview/boot.js#L25) | Show what's happening under the progress bar. |
| [`fmtMB()`](preview/boot.js#L27) | Bytes as '12.3 MB'. |
| [`fail()`](preview/boot.js#L35-L43) | Stop with a clear message (and which files were blocked, if any) instead of a frozen progress bar. |
| [`cachedFetch()`](preview/boot.js#L68-L76) | Fetch a file, using the copy saved in the browser's cache when there is one - so the second visit starts in seconds. |
| [`tick()`](preview/boot.js#L84-L89) | Move the progress bar forward by n bytes. |
| [`countedFetch()`](preview/boot.js#L91-L113) | Fetch a file while counting its bytes for the progress bar, with a clear error if the host refuses it. |
| [`crc32()`](preview/boot.js#L126-L130) | The checksum every file in a .zip needs (rebuilding archives in the browser). |
| [`makeZip()`](preview/boot.js#L132-L158) | entries: [{ name, data: Uint8Array }] -> a valid .zip (no compression) as a Blob. |
| [`rebuildArchive()`](preview/boot.js#L160-L170) | Turn one unpacked archive (JSON of text files + .wasm files) back into the .zip Pyodide expects. |
| [`loadScript()`](preview/boot.js#L190-L198) | Load a script file and wait for it to finish. |
| [`withWatchdog()`](preview/boot.js#L201-L211) | Give up with a clear message if a download failed, or nothing has arrived for a while. |
| [`boot()`](preview/boot.js#L217-L281) | Start the preview: load Python into the page, rebuild and install the libraries, unpack AjaxOS's code, start the app with demo data, then load the normal website talking to it. |
| [`refreshWebsiteFiles()`](preview/boot.js#L285-L293) | After an update, make the browser fetch the website's modules again instead of reusing old copies, so it never runs a mix of old and new files. Skipped when the version hasn't changed. |

#### preview/bridge.py

| Name | What it does |
| --- | --- |
| [`_run_inline()`](preview/bridge.py#L33-L35) | In the browser there are no threads, so 'run this in a worker thread' just runs it right away. |
| [`start()`](preview/bridge.py#L100-L110) | Create the tables and the demo data (only if the database is empty). Returns a status line. |
| [`request()`](preview/bridge.py#L113-L157) | Run one API request through the FastAPI app and return {status, json, body} as JSON text. |
| [`request.receive()`](preview/bridge.py#L129-L135) | Hand the app the request body once, then say the browser hung up. |
| [`request.send()`](preview/bridge.py#L139-L145) | Collect the app's reply: its status and headers first, then the body in pieces. |
| [`_remember_cookie()`](preview/bridge.py#L160-L168) | Keep the sign-in cookie the way a browser would (forget it when the server deletes it). |

#### scripts/bigquery_schema.py

| Name | What it does |
| --- | --- |
| [`main()`](scripts/bigquery_schema.py#L29-L68) | List the dataset's tables and columns (names and types only, never data) into a JSON file, using the same read- only client as the server. |

#### scripts/build_preview.py

| Name | What it does |
| --- | --- |
| [`fetch()`](scripts/build_preview.py#L45-L52) | Download once into the cache; later builds reuse the file. |
| [`resolve()`](scripts/build_preview.py#L55-L66) | Every Pyodide package needed by `names`, following dependencies. |
| [`sqlmodel_wheel()`](scripts/build_preview.py#L69-L74) | Download SQLModel from PyPI (it isn't in Pyodide's own package list) - cached after the first time. |
| [`app_files()`](scripts/build_preview.py#L77-L93) | Every file the browser's Python needs, as {path: source}: ajaxos (minus the website), the bridge, SQLModel, and the non-website files the CheatSheet can show. |
| [`unpack_archive()`](scripts/build_preview.py#L96-L115) | Store one .zip/.whl as {text files -> one JSON} + {wasm files -> .wasm files}. Returns (json name, bytes). |
| [`build()`](scripts/build_preview.py#L118-L188) | Make the whole build/preview folder: Python for the browser, AjaxOS's code as app.json, the website files, and a version stamp so browsers pick up changes. |

#### scripts/cheatsheet.py

| Name | What it does |
| --- | --- |
| [`Symbol`](scripts/cheatsheet.py#L54-L64) | One named piece of code: where it is (lines `start`..`end`) and its own explanation. |
| [`_first_paragraph()`](scripts/cheatsheet.py#L69-L72) | The first paragraph of a comment, on one line - the bit the function index shows. |
| [`_comment_above()`](scripts/cheatsheet.py#L75-L84) | The comment lines directly above line `index` (0-based), e.g. the `#` lines over a constant. |
| [`python_symbols()`](scripts/cheatsheet.py#L87-L131) | Every function, method, class and module-level constant in a Python file, with its docstring. |
| [`python_symbols.route_of()`](scripts/cheatsheet.py#L100-L106) | If a function is an API route (@router.get(...)), its method and full address, e.g. 'GET /api/cmic/jobs'. |
| [`python_symbols.visit()`](scripts/cheatsheet.py#L108-L128) | Walk a block of code, recording each function, class and method (with nested ones named outer.inner) and module-level constants. |
| [`js_block_end()`](scripts/cheatsheet.py#L144-L235) | The last line (0-based) of the statement starting on line `start`. |
| [`_js_doc()`](scripts/cheatsheet.py#L238-L256) | The comment just above line `index`: a /** ... */ block, or // lines. Falls back to a trailing // on the line itself. |
| [`js_symbols()`](scripts/cheatsheet.py#L259-L308) | Every function, class, method and top-level constant in a JS file, with the comment above it. |
| [`file_summary()`](scripts/cheatsheet.py#L311-L350) | A file's opening comment, first paragraph (plus its ELI5 paragraph): what the whole file is for. |
| [`Code`](scripts/cheatsheet.py#L355-L409) | Every indexed file's text and symbols, and how to turn a reference into line numbers. |
| [`Code.__init__()`](scripts/cheatsheet.py#L358-L374) | Read every file the CheatSheet indexes and find the named pieces in each. |
| [`Code.resolve()`](scripts/cheatsheet.py#L376-L405) | 'path', 'path:name' or 'path:"text"' -> {path, start, end, name}. Raises ValueError if it doesn't exist. |
| [`Code.missing()`](scripts/cheatsheet.py#L407-L409) | Functions, methods and classes that must have an explanation but don't. |
| [`github_link()`](scripts/cheatsheet.py#L412-L416) | The relative link GitHub turns into 'open this file at these lines'. |
| [`slug()`](scripts/cheatsheet.py#L421-L423) | GitHub's heading anchor: lower case, punctuation dropped, spaces become hyphens. |
| [`plain()`](scripts/cheatsheet.py#L426-L429) | Markdown inline text without the markup (for anchors and the contents). |
| [`inline()`](scripts/cheatsheet.py#L435-L468) | Markdown inline text -> a list the CheatSheet page draws safely: strings, and {b/i/c/a: ...} pieces. |
| [`to_github()`](scripts/cheatsheet.py#L471-L479) | Turn (@ref) links into GitHub line links; leave everything else as written. |
| [`to_github.sub()`](scripts/cheatsheet.py#L473-L478) | Replace one (@ref) with its GitHub line link; leave it alone if it can't be found (build() reports it). |
| [`Chapter`](scripts/cheatsheet.py#L482-L491) | One docs/cheatsheet/*.md file: its title, the tools it explains, and its text. |
| [`read_chapters()`](scripts/cheatsheet.py#L494-L508) | Load docs/cheatsheet/*.md in file-name order. Each starts with '## Title' and may carry <!-- tools: a, b --> (which AjaxOS pages open this chapter) and <!-- summary: ... --> lines. |
| [`blocks()`](scripts/cheatsheet.py#L511-L573) | A chapter's markdown -> blocks: heading, p, ul, ol, table, note, code. |
| [`build()`](scripts/cheatsheet.py#L592-L669) | Everything the two output files hold, plus any broken references. |
| [`build.unique()`](scripts/cheatsheet.py#L601-L608) | A heading's anchor, numbered like GitHub does when the same heading appears twice. |
| [`dump_json()`](scripts/cheatsheet.py#L672-L678) | Stable, compact JSON (one chapter per line keeps diffs readable). |
| [`main()`](scripts/cheatsheet.py#L681-L709) | Rebuild CheatSheet.md and cheatsheet.json, or with --check fail if they're stale, or with --missing list functions nobody has explained yet. |

#### scripts/vendor_icons.py

| Name | What it does |
| --- | --- |
| [`main()`](scripts/vendor_icons.py#L39-L62) | Copy the icons AjaxOS uses out of the Lucide icon package into static/js/ui/icons.js, so no icon is fetched from the internet. |

#### tests/conftest.py

| Name | What it does |
| --- | --- |
| [`app()`](tests/conftest.py#L26-L28) | *No explanation yet.* |
| [`_client()`](tests/conftest.py#L31-L37) | *No explanation yet.* |
| [`admin()`](tests/conftest.py#L40-L42) | *No explanation yet.* |
| [`pm()`](tests/conftest.py#L45-L47) | *No explanation yet.* |
| [`superintendent()`](tests/conftest.py#L50-L52) | *No explanation yet.* |
| [`viewer()`](tests/conftest.py#L55-L57) | *No explanation yet.* |
| [`guest()`](tests/conftest.py#L60-L63) | Someone from outside the company (an owner's rep): a viewer whose email isn't on a company domain. |
| [`pid()`](tests/conftest.py#L66-L69) | The id of the main demo project (24-031). |

#### tests/test_accounts.py

| Name | What it does |
| --- | --- |
| [`_anon()`](tests/test_accounts.py#L28-L32) | *No explanation yet.* |
| [`test_setup_codes_are_random_readable_and_compared_loosely()`](tests/test_accounts.py#L35-L41) | Checks that setup codes are random readable and compared loosely. |
| [`test_acc3_password_rules()`](tests/test_accounts.py#L44-L48) | Checks that acc3 password rules. |
| [`test_name_from_email()`](tests/test_accounts.py#L51-L53) | Checks that name from email. |
| [`test_acc1_admin_issued_code_works_once_until_it_expires()`](tests/test_accounts.py#L56-L69) | Checks that acc1 admin issued code works once until it expires. |
| [`test_acc2_server_code_works_once_per_code_and_only_for_named_admins()`](tests/test_accounts.py#L72-L85) | Checks that acc2 server code works once per code and only for named admins. |
| [`test_ensure_admins_adds_and_promotes_but_never_demotes()`](tests/test_accounts.py#L88-L100) | Checks that ensure admins adds and promotes but never demotes. |
| [`test_acc6_demo_data_only_goes_into_a_demo_database()`](tests/test_accounts.py#L103-L113) | Checks that acc6 demo data only goes into a demo database. |
| [`test_admin_adds_a_person_who_sets_their_own_password()`](tests/test_accounts.py#L116-L142) | Checks that admin adds a person who sets their own password. |
| [`test_only_admins_add_people_and_nobody_resets_themselves()`](tests/test_accounts.py#L145-L149) | Checks that only admins add people and nobody resets themselves. |
| [`test_acc4_too_many_wrong_tries_and_that_email_waits()`](tests/test_accounts.py#L152-L159) | Checks that acc4 too many wrong tries and that email waits. |
| [`test_adding_a_building_department()`](tests/test_accounts.py#L162-L168) | Checks that adding a building department. |
| [`test_old_demo_databases_get_the_new_demo_domain()`](tests/test_accounts.py#L171-L183) | Checks that old demo databases get the new demo domain. |
| [`test_demo_link_only_on_a_live_site_and_only_https()`](tests/test_accounts.py#L186-L196) | Checks that demo link only on a live site and only https. |

#### tests/test_api.py

| Name | What it does |
| --- | --- |
| [`test_login_required()`](tests/test_api.py#L7-L12) | Checks that login required. |
| [`test_csrf_header_required()`](tests/test_api.py#L15-L18) | Checks that csrf header required. |
| [`test_security_headers()`](tests/test_api.py#L21-L24) | Checks that security headers. |
| [`test_me_and_tools()`](tests/test_api.py#L27-L32) | Checks that me and tools. |
| [`test_portfolio_visibility()`](tests/test_api.py#L35-L40) | Checks that portfolio visibility. |
| [`test_every_live_tool_answers()`](tests/test_api.py#L43-L50) | Checks that every live tool answers. |
| [`test_viewer_cannot_write_or_see_money()`](tests/test_api.py#L53-L56) | Checks that viewer cannot write or see money. |
| [`test_rfi_lifecycle()`](tests/test_api.py#L59-L65) | Checks that rfi lifecycle. |
| [`test_submittal_create_links_to_schedule()`](tests/test_api.py#L68-L75) | Checks that submittal create links to schedule. |
| [`test_daily_log_save_and_autofill()`](tests/test_api.py#L78-L87) | Checks that daily log save and autofill. |
| [`test_delivery_rules()`](tests/test_api.py#L90-L97) | Checks that delivery rules. |
| [`test_progress_update_recalculates()`](tests/test_api.py#L100-L105) | Checks that progress update recalculates. |
| [`test_status_report_snapshot()`](tests/test_api.py#L108-L114) | Checks that status report snapshot. |
| [`test_preferences_round_trip()`](tests/test_api.py#L117-L119) | Checks that preferences round trip. |
| [`test_search_finds_rfi_and_project()`](tests/test_api.py#L122-L125) | Checks that search finds rfi and project. |
| [`test_money_is_redacted_for_roles_without_budget()`](tests/test_api.py#L128-L133) | Checks that money is redacted for roles without budget. |
| [`test_cache_headers_keep_updates_consistent()`](tests/test_api.py#L136-L140) | Website files must be re-checked (no-cache) so an update never mixes old and new files; API answers aren't stored. |
| [`test_sqlite_journal_setting_only_accepts_sqlite_modes()`](tests/test_api.py#L143-L150) | AJAXOS_SQLITE_JOURNAL goes into a PRAGMA, so only SQLite's own journal modes are accepted. |

#### tests/test_bigquery.py

| Name | What it does |
| --- | --- |
| [`_key_info()`](tests/test_bigquery.py#L37-L42) | *No explanation yet.* |
| [`creds()`](tests/test_bigquery.py#L48-L49) | *No explanation yet.* |
| [`FakeClient`](tests/test_bigquery.py#L55-L95) | Just enough of google.cloud.bigquery.Client, recording every call made on it. |
| [`FakeClient.__init__()`](tests/test_bigquery.py#L58-L62) | *No explanation yet.* |
| [`FakeClient._name()`](tests/test_bigquery.py#L64-L66) | *No explanation yet.* |
| [`FakeClient.list_tables()`](tests/test_bigquery.py#L68-L70) | *No explanation yet.* |
| [`FakeClient.get_table()`](tests/test_bigquery.py#L72-L76) | *No explanation yet.* |
| [`FakeClient.list_rows()`](tests/test_bigquery.py#L78-L81) | *No explanation yet.* |
| [`FakeClient.query()`](tests/test_bigquery.py#L83-L91) | *No explanation yet.* |
| [`FakeClient.test_iam_permissions()`](tests/test_bigquery.py#L93-L95) | Checks that iam permissions. |
| [`make()`](tests/test_bigquery.py#L113-L115) | *No explanation yet.* |
| [`test_guard_refuses_anything_but_one_select()`](tests/test_bigquery.py#L121-L139) | Checks that guard refuses anything but one select. |
| [`test_guard_allows_plain_select_with_awkward_column_names()`](tests/test_bigquery.py#L142-L144) | Checks that guard allows plain select with awkward column names. |
| [`test_names_are_checked_before_they_reach_sql()`](tests/test_bigquery.py#L147-L152) | Checks that names are checked before they reach sql. |
| [`test_values_are_parameters_never_text()`](tests/test_bigquery.py#L155-L157) | Checks that values are parameters never text. |
| [`test_only_five_read_calls_are_ever_made_on_the_client()`](tests/test_bigquery.py#L160-L172) | If someone adds client.insert_rows / delete_table / load_table_... this test fails the build. |
| [`test_nothing_else_talks_to_bigquery()`](tests/test_bigquery.py#L175-L183) | Checks that nothing else talks to bigquery. |
| [`test_real_client_is_limited_to_the_read_only_scope()`](tests/test_bigquery.py#L189-L193) | Checks that real client is limited to the read only scope. |
| [`test_personal_sign_in_is_refused()`](tests/test_bigquery.py#L196-L200) | Checks that personal sign in is refused. |
| [`test_wider_scope_fails_bq1_and_nothing_is_read()`](tests/test_bigquery.py#L203-L209) | Checks that wider scope fails bq1 and nothing is read. |
| [`test_read_only_account_passes_every_check()`](tests/test_bigquery.py#L215-L219) | Checks that read only account passes every check. |
| [`test_account_that_could_change_data_is_refused()`](tests/test_bigquery.py#L222-L228) | Checks that account that could change data is refused. |
| [`test_account_without_read_rights_fails_bq3()`](tests/test_bigquery.py#L231-L233) | Checks that account without read rights fails bq3. |
| [`test_select_sends_one_capped_parameterised_select_via_jobs_query()`](tests/test_bigquery.py#L236-L244) | Checks that select sends one capped parameterised select via jobs query. |
| [`test_select_refuses_unknown_columns_before_querying()`](tests/test_bigquery.py#L247-L251) | Checks that select refuses unknown columns before querying. |
| [`test_preview_reads_pages_without_a_query()`](tests/test_bigquery.py#L254-L258) | Checks that preview reads pages without a query. |
| [`test_map_problems_are_explained()`](tests/test_bigquery.py#L273-L280) | Checks that map problems are explained. |
| [`test_map_checked_against_real_columns()`](tests/test_bigquery.py#L283-L289) | Checks that map checked against real columns. |
| [`test_money_becomes_cents_without_floating_point_drift()`](tests/test_bigquery.py#L292-L297) | Checks that money becomes cents without floating point drift. |
| [`test_full_cmic_sync_reads_first_then_replaces_rows()`](tests/test_bigquery.py#L300-L338) | Checks that full cmic sync reads first then replaces rows. |
| [`test_failed_read_changes_nothing()`](tests/test_bigquery.py#L341-L365) | Checks that failed read changes nothing. |
| [`test_bigquery_admin_routes_are_admin_only()`](tests/test_bigquery.py#L371-L377) | Checks that bigquery admin routes are admin only. |
| [`test_underbilling_report_read_from_bigquery_matches_the_spreadsheet()`](tests/test_bigquery.py#L380-L405) | Same report table as BGI's Excel export: BigQuery types in, identical figures out, one SELECT. |
| [`test_underbilling_table_missing_columns_is_explained()`](tests/test_bigquery.py#L408-L413) | Checks that underbilling table missing columns is explained. |

#### tests/test_build_preview.py

| Name | What it does |
| --- | --- |
| [`_make_wheel()`](tests/test_build_preview.py#L24-L28) | *No explanation yet.* |
| [`test_unpack_keeps_text_and_wasm_exactly()`](tests/test_build_preview.py#L31-L51) | Checks that unpack keeps text and wasm exactly. |
| [`test_unpack_refuses_unknown_binaries()`](tests/test_build_preview.py#L54-L58) | Checks that unpack refuses unknown binaries. |

#### tests/test_cheatsheet.py

| Name | What it does |
| --- | --- |
| [`test_every_link_resolves_and_files_are_up_to_date()`](tests/test_cheatsheet.py#L25-L30) | Every @code and #heading link resolves, and the committed CheatSheet.md / cheatsheet.json match a fresh build. |
| [`test_every_function_has_an_explanation()`](tests/test_cheatsheet.py#L33-L36) | Every function, method and class (outside tests) carries its own plain-English comment. |
| [`test_every_tool_has_a_chapter()`](tests/test_cheatsheet.py#L39-L44) | Each tool (live or on the way) opens a chapter from its page's book button. |
| [`test_links_point_at_the_named_code()`](tests/test_cheatsheet.py#L47-L57) | A symbol link lands on the line that defines it (so line numbers can't drift). |
| [`test_json_matches_markdown_anchors()`](tests/test_cheatsheet.py#L60-L66) | The in-app reader and GitHub use the same heading anchors. |
| [`test_code_viewer_serves_only_listed_files()`](tests/test_cheatsheet.py#L69-L76) | The code viewer hands out CheatSheet files and nothing else (no ../, no .env, no database). |
| [`test_code_viewer_needs_sign_in()`](tests/test_cheatsheet.py#L79-L83) | Nobody signed out can read code through it. |
| [`test_builder_and_viewer_agree_on_the_file_list()`](tests/test_cheatsheet.py#L86-L90) | Every file the CheatSheet indexes is one the server's code viewer may hand out. |

#### tests/test_cmic_access.py

| Name | What it does |
| --- | --- |
| [`person()`](tests/test_cmic_access.py#L18-L19) | *No explanation yet.* |
| [`test_company_email_rule_is_an_exact_domain_match()`](tests/test_cmic_access.py#L22-L28) | Checks that company email rule is an exact domain match. |
| [`test_admin_choice_beats_the_domain()`](tests/test_cmic_access.py#L31-L34) | Checks that admin choice beats the domain. |
| [`test_gate_sits_on_top_of_the_role()`](tests/test_cmic_access.py#L37-L41) | Checks that gate sits on top of the role. |
| [`test_menus_and_routes_agree_for_an_outside_person()`](tests/test_cmic_access.py#L44-L50) | Checks that menus and routes agree for an outside person. |
| [`test_admin_can_switch_one_person_on_and_off()`](tests/test_cmic_access.py#L53-L68) | Checks that admin can switch one person on and off. |
| [`test_cmic_data_rows_and_filter_choices()`](tests/test_cmic_access.py#L71-L83) | Checks that cmic data rows and filter choices. |
| [`test_my_jobs_are_saved_per_person_and_validated()`](tests/test_cmic_access.py#L86-L95) | Checks that my jobs are saved per person and validated. |
| [`test_reports_remember_their_jobs_and_stay_private()`](tests/test_cmic_access.py#L98-L114) | Checks that reports remember their jobs and stay private. |
| [`test_menu_says_why_cmic_is_locked()`](tests/test_cmic_access.py#L117-L123) | An outside person's menu marks the CMiC tools as blocked by the email lock (not by their role). |

#### tests/test_cpm.py

| Name | What it does |
| --- | --- |
| [`test_calendar_skips_weekends()`](tests/test_cpm.py#L11-L15) | Checks that calendar skips weekends. |
| [`test_simple_chain_and_parallel_branch()`](tests/test_cpm.py#L18-L28) | Checks that simple chain and parallel branch. |
| [`test_lag_and_start_to_start()`](tests/test_cpm.py#L31-L34) | Checks that lag and start to start. |
| [`test_contract_date_gives_negative_float_when_late()`](tests/test_cpm.py#L37-L40) | Checks that contract date gives negative float when late. |
| [`test_progress_and_data_date()`](tests/test_cpm.py#L43-L53) | Checks that progress and data date. |
| [`test_out_of_sequence_and_open_ends_are_reported()`](tests/test_cpm.py#L56-L60) | Checks that out of sequence and open ends are reported. |
| [`test_logic_loop_is_refused()`](tests/test_cpm.py#L63-L65) | Checks that logic loop is refused. |

#### tests/test_health_lists.py

| Name | What it does |
| --- | --- |
| [`test_clean_rows_matches_columns_loosely_and_refuses_bad_rows()`](tests/test_health_lists.py#L17-L25) | Checks that clean rows matches columns loosely and refuses bad rows. |
| [`test_srh7_each_list_goes_live_when_its_system_is_connected()`](tests/test_health_lists.py#L28-L32) | Checks that srh7 each list goes live when its system is connected. |
| [`test_a_system_can_push_a_list_and_people_can_edit_it()`](tests/test_health_lists.py#L35-L64) | Checks that a system can push a list and people can edit it. |
| [`test_saving_a_review_twice_on_one_day_replaces_it()`](tests/test_health_lists.py#L67-L76) | Checks that saving a review twice on one day replaces it. |
| [`test_admins_add_projects_by_hand()`](tests/test_health_lists.py#L79-L94) | Checks that admins add projects by hand. |

#### tests/test_health_scorecard.py

| Name | What it does |
| --- | --- |
| [`test_every_rule_fires_where_expected()`](tests/test_health_scorecard.py#L43-L50) | Checks that every rule fires where expected. |
| [`test_latest_safe_submission_date_is_need_minus_lead_review_prep()`](tests/test_health_scorecard.py#L53-L56) | Checks that latest safe submission date is need minus lead review prep. |
| [`test_lookahead_and_review_allowance_change_the_answer()`](tests/test_health_scorecard.py#L59-L64) | Checks that lookahead and review allowance change the answer. |
| [`test_no_records_means_no_index()`](tests/test_health_scorecard.py#L67-L68) | Checks that no records means no index. |
| [`test_matches_the_original_prototype_backend()`](tests/test_health_scorecard.py#L71-L78) | Same answers as the Ajax prototype's backend/server.py, for every severity. |
| [`test_csv_import_reads_loose_headers_and_refuses_duplicates()`](tests/test_health_scorecard.py#L81-L90) | Checks that csv import reads loose headers and refuses duplicates. |
| [`test_health_report_and_roles()`](tests/test_health_scorecard.py#L96-L105) | Checks that health report and roles. |
| [`test_snapshot_save_list_delete()`](tests/test_health_scorecard.py#L108-L114) | Checks that snapshot save list delete. |
| [`test_csv_import_links_to_the_live_schedule()`](tests/test_health_scorecard.py#L117-L127) | Checks that csv import links to the live schedule. |
| [`test_due_dates_clamp_to_short_months()`](tests/test_health_scorecard.py#L133-L136) | Checks that due dates clamp to short months. |
| [`test_status_rules()`](tests/test_health_scorecard.py#L139-L144) | Checks that status rules. |
| [`test_scorecard_checklist_tick_and_roles()`](tests/test_health_scorecard.py#L147-L161) | Checks that scorecard checklist tick and roles. |
| [`test_regional_view_respects_project_visibility()`](tests/test_health_scorecard.py#L164-L168) | Checks that regional view respects project visibility. |
| [`test_only_executives_and_admins_change_the_shared_checklist()`](tests/test_health_scorecard.py#L171-L178) | Checks that only executives and admins change the shared checklist. |
| [`test_saved_health_review_shows_as_evidence()`](tests/test_health_scorecard.py#L181-L185) | Checks that saved health review shows as evidence. |

#### tests/test_live_mode.py

| Name | What it does |
| --- | --- |
| [`test_live_site_has_no_demo_data_and_waits_for_its_connectors()`](tests/test_live_mode.py#L55-L93) | Checks that live site has no demo data and waits for its connectors. |

#### tests/test_preview_bridge.py

| Name | What it does |
| --- | --- |
| [`test_bridge_runs_the_app_in_process()`](tests/test_preview_bridge.py#L37-L45) | Checks that bridge runs the app in process. |

#### tests/test_rules.py

| Name | What it does |
| --- | --- |
| [`job()`](tests/test_rules.py#L8-L12) | *No explanation yet.* |
| [`test_bgi_formulas()`](tests/test_rules.py#L15-L22) | Checks that bgi formulas. |
| [`test_bgi_plausibility_flags()`](tests/test_rules.py#L25-L27) | Checks that bgi plausibility flags. |
| [`booking()`](tests/test_rules.py#L30-L34) | *No explanation yet.* |
| [`test_delivery_approved_when_all_rules_pass()`](tests/test_rules.py#L41-L42) | Checks that delivery approved when all rules pass. |
| [`test_delivery_notice_and_gate_rules()`](tests/test_rules.py#L45-L49) | Checks that delivery notice and gate rules. |
| [`test_delivery_slot_full_and_review_flags()`](tests/test_rules.py#L52-L55) | Checks that delivery slot full and review flags. |
| [`test_delivery_too_early_needs_reason()`](tests/test_rules.py#L58-L63) | Checks that delivery too early needs reason. |

#### tests/test_underbilling_api.py

| Name | What it does |
| --- | --- |
| [`_xlsx()`](tests/test_underbilling_api.py#L23-L24) | *No explanation yet.* |
| [`test_schedule_adds_up_and_uses_last_months_export()`](tests/test_underbilling_api.py#L27-L38) | Checks that schedule adds up and uses last months export. |
| [`test_job_detail_shows_every_formula_and_ap_by_category()`](tests/test_underbilling_api.py#L41-L48) | Checks that job detail shows every formula and ap by category. |
| [`test_roles()`](tests/test_underbilling_api.py#L51-L59) | Checks that roles. |
| [`test_load_an_xlsx_export_for_its_own_month_and_replace_it()`](tests/test_underbilling_api.py#L62-L96) | Checks that load an xlsx export for its own month and replace it. |
| [`test_bad_files_get_plain_answers()`](tests/test_underbilling_api.py#L99-L110) | Checks that bad files get plain answers. |
| [`test_issued_schedule_is_checked_against_cmic()`](tests/test_underbilling_api.py#L113-L125) | Checks that issued schedule is checked against cmic. |
| [`test_excel_download_opens_and_ties_out()`](tests/test_underbilling_api.py#L128-L134) | Checks that excel download opens and ties out. |

#### tests/test_underbilling_report.py

| Name | What it does |
| --- | --- |
| [`_workbook()`](tests/test_underbilling_report.py#L26-L37) | *No explanation yet.* |
| [`test_xlsx_reader_preferred_sheet_and_cell_types()`](tests/test_underbilling_report.py#L40-L45) | Checks that xlsx reader preferred sheet and cell types. |
| [`test_xlsx_reader_falls_back_and_rejects_non_excel()`](tests/test_underbilling_report.py#L48-L56) | Checks that xlsx reader falls back and rejects non excel. |
| [`test_xlsx_writer_round_trips_through_the_reader()`](tests/test_underbilling_report.py#L59-L66) | Checks that xlsx writer round trips through the reader. |
| [`test_xlsx_writer_output_opens_in_an_independent_reader()`](tests/test_underbilling_report.py#L69-L73) | Checks that xlsx writer output opens in an independent reader. |
| [`test_money_is_held_in_whole_cents()`](tests/test_underbilling_report.py#L79-L85) | Checks that money is held in whole cents. |
| [`test_dates_from_excel_serials_and_text()`](tests/test_underbilling_report.py#L88-L94) | Checks that dates from excel serials and text. |
| [`test_sub_jobs_sorted_into_ap_categories_by_name()`](tests/test_underbilling_report.py#L97-L107) | Checks that sub jobs sorted into ap categories by name. |
| [`test_export_derives_underbilling_and_cash_itself_and_checks_the_file()`](tests/test_underbilling_report.py#L113-L120) | Checks that export derives underbilling and cash itself and checks the file. |
| [`test_a_wrong_figure_in_the_file_is_caught_not_trusted()`](tests/test_underbilling_report.py#L123-L128) | Checks that a wrong figure in the file is caught not trusted. |
| [`test_missing_columns_and_empty_sheets_give_a_plain_error()`](tests/test_underbilling_report.py#L131-L135) | Checks that missing columns and empty sheets give a plain error. |
| [`test_ap_by_category_requested_categories_always_show_and_tie_out()`](tests/test_underbilling_report.py#L138-L144) | Checks that ap by category requested categories always show and tie out. |
| [`test_bigquery_rows_with_struct_sub_jobs_read_the_same_as_the_spreadsheet()`](tests/test_underbilling_report.py#L147-L159) | Straight from BigQuery the sub-jobs arrive as structs, not JSON text; the answers must not change. |
| [`test_schedule_parses_amounts_dates_quoted_commas_and_printed_totals()`](tests/test_underbilling_report.py#L177-L184) | Checks that schedule parses amounts dates quoted commas and printed totals. |
| [`test_report_totals_change_ranking_section_rule_and_the_join_to_excel()`](tests/test_underbilling_report.py#L187-L197) | Checks that report totals change ranking section rule and the join to excel. |
| [`test_a_subtotal_that_does_not_add_up_is_reported()`](tests/test_underbilling_report.py#L200-L204) | Checks that a subtotal that does not add up is reported. |
| [`test_excel_only_schedule_is_built_by_rule_from_the_export()`](tests/test_underbilling_report.py#L207-L217) | Checks that excel only schedule is built by rule from the export. |
| [`test_last_month_comes_from_last_months_stored_export()`](tests/test_underbilling_report.py#L220-L234) | AjaxOS addition (BGI's roadmap): S5 change, new and cleared lines without an issued schedule. |

#### tests/tests_support.py

| Name | What it does |
| --- | --- |
| [`sub()`](tests/tests_support.py#L13-L18) | *No explanation yet.* |
| [`_js_str()`](tests/tests_support.py#L21-L23) | String(x) as JavaScript writes numbers (5000.5 -> '5000.5', 600000 -> '600000'). |
| [`job_row()`](tests/tests_support.py#L26-L37) | *No explanation yet.* |
| [`job_row.s()`](tests/tests_support.py#L27-L28) | *No explanation yet.* |
| [`D()`](tests/tests_support.py#L40-L41) | *No explanation yet.* |
| [`sample_rows()`](tests/tests_support.py#L44-L53) | *No explanation yet.* |

[Back to contents](#contents)
