<!-- summary: the made-up projects, people and CMiC months that fill an empty AjaxOS -->
## Demo data

The repository is public, so it never holds real project data. Instead an empty AjaxOS fills itself with made-up but
realistic data, so every page has something to show and every rule has something to check.

- [seed_demo](@ajaxos/services/seed.py:seed_demo) creates demo people (one per role, all with the same demo password),
  companies, building departments and five fictional projects from [PROJECTS](@ajaxos/services/seed.py:PROJECTS).
- [_seed_project](@ajaxos/services/seed.py:_seed_project) builds each project completely: a schedule from a
  [template](@ajaxos/services/seed.py:schedule_template) with real critical-path dates, submittals, RFIs, daily logs,
  deliveries, inspections, budget, change orders and billing months, all consistent with each other.
- [demo_cmic.build](@ajaxos/services/demo_cmic.py:build) makes three months of fictional CMiC exports covering the demo
  projects plus made-up jobs, with a few planted errors (E1, E6, P1, P2) so the data checks have something to catch.
- [ensure_demo_guest](@ajaxos/services/seed.py:ensure_demo_guest) adds an owner's representative from outside the company,
  so you can see the [company-email lock](#the-cmic-company-email-lock) keep them out of CMiC data.

Everything uses a fixed random seed, so the demo is the same every time. The sign-in page lists one demo account per role
([demo_accounts](@ajaxos/api/auth.py:demo_accounts)) when demo mode is on. Delete `data/ajaxos.db` to start fresh.

The demo people's emails end in `ajax.example` ([DEMO_EMAIL_DOMAIN](@ajaxos/config.py:DEMO_EMAIL_DOMAIN)): `.example` is
reserved for examples, so a demo account can never share an address with a real employee. Older demo databases used the
company's real domain; [move_demo_emails](@ajaxos/services/seed.py:move_demo_emails) renames them on start-up.

### Live mode: no demo data

With `AJAXOS_DEMO_MODE=0` AjaxOS is in **live mode**, the way the real site runs. Nothing made-up is ever added:
[lifespan](@ajaxos/main.py:lifespan) skips the demo and instead runs
[ensure_admins](@ajaxos/services/accounts.py:ensure_admins) (see [first sign-in](#first-sign-in-setup-codes)).

Tools whose outside system isn't connected yet don't show an empty page; they show the same hazard tape as an unbuilt
tool, saying what they're waiting for ("starts working when Procore is connected"). Each tool's
[needs](@ajaxos/registry.py:needs_of) come from its data source (Portfolio needs Procore or CMiC, because that's where
projects come from); [waiting_for](@ajaxos/registry.py:waiting_for) checks which of them is connected, and
[tool_status](@ajaxos/registry.py:tool_status) turns that into "live" or "construction". The menus and the server's
guard both ask tool_status, so a waiting tool can't be opened by typing its address either. Tools that run on AjaxOS's
own records (Users, Integrations, AHJ Portals, the CheatSheet, Deliveries, Inspections) work from day one, and so
does [Submittal & RFI Health](#where-the-data-comes-from), which can run on a project's own lists. With no projects yet,
project tools say so instead of opening ([noProjects](@ajaxos/static/js/shell/page.js:noProjects)), and an admin can
add a project by hand ([addProjectDialog](@ajaxos/static/js/shell/shell.js:addProjectDialog)). The Status Report needs at
least one system to cross-check, so it waits too, and Project Home shows a dash with what each figure waits for rather
than zeros that look real ([waits](@ajaxos/static/js/views/home.js:waits)).

**The Demo button.** A live site can still offer the demo, safely: the demo runs as a *separate* server with its own
made-up database (on Azure, the `ajaxos-demo` app). The live site's `AJAXOS_DEMO_URL` setting points to it
([demo_link](@ajaxos/api/auth.py:demo_link)), and the sign-in page then shows a **Demo** button that opens the demo site
signed in as its administrator (a link ending `#/login?demo=admin`). Being "admin" there means admin over made-up
projects only; nothing on the demo server can reach the live data.

One more lock, **ACC-6**: demo data only ever goes into a demo database, meaning an empty one or one holding nobody but
demo people ([is_demo_database](@ajaxos/services/accounts.py:is_demo_database)). So switching demo mode on by mistake
over a live database adds nothing made-up next to real records.
