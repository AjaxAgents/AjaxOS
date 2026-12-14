<!-- summary: the journey of one click, from your browser to the database and back -->
## How it all fits together

Think of AjaxOS as a restaurant. The **website** is the dining room: menus, tables, waiters. The **server** is the
kitchen: it keeps the ingredients (the database) and cooks answers. The **API** is the order slip passed
between them. **Connectors** are the delivery trucks that bring ingredients in from other suppliers (Procore,
P6, CMiC). Nobody in the dining room walks into the kitchen; everything goes through an order slip, and the
kitchen checks every slip before it cooks.

### The journey of one click

Say a project manager opens the RFIs page of project 12. Here's what happens, step by step:

1. The address bar changes to `#/p/12/rfis`. The [router](@ajaxos/static/js/core/router.js:parseRoute) reads
   that address and works out "project 12, tool rfis".
2. [The website's start-up file](@ajaxos/static/js/app.js:route) checks the tool exists and that this person
   may open it, then loads [the RFIs page](@ajaxos/static/js/views/rfis.js:render).
3. The page asks the server for the list with [api.get](@ajaxos/static/js/core/api.js:request). Every request
   carries the person's sign-in cookie and a safety header.
4. On the server, the request first passes [the security middleware](@ajaxos/main.py:SecurityMiddleware), which
   refuses changes that lack the safety header and stamps safety rules on every reply.
5. It reaches [the RFI route](@ajaxos/api/pm.py:list_rfis). Before the route runs, its
   [guard](@ajaxos/security.py:require) checks the person's role may read RFIs, and
   [load_project](@ajaxos/security.py:load_project) checks they're on project 12's team.
6. The route reads the RFIs from the database (the [RFI table](@ajaxos/models.py:RFI)), adds what AjaxOS works
   out itself (days open, overdue, which schedule activity it affects) in
   [rfi_out](@ajaxos/api/pm.py:rfi_out), and sends the list back.
7. The page draws the table with [DataTable](@ajaxos/static/js/ui/table.js:DataTable), using
   [the html template](@ajaxos/static/js/core/dom.js:html) so nothing typed into an RFI can ever run as code.

Every page in AjaxOS follows this same path. Learn it once and you can follow any feature.

### Where things live

| Folder | What's in it |
| --- | --- |
| `ajaxos/` | The server: [settings](@ajaxos/config.py:Settings), [the data model](@ajaxos/models.py), [who may use what](@ajaxos/registry.py), [sign-in and permissions](@ajaxos/security.py) |
| `ajaxos/api/` | One file of routes per area, like [field.py](@ajaxos/api/field.py) for daily logs, deliveries and inspections |
| `ajaxos/services/` | The business rules, kept apart from the routes so they can be tested on their own, like [the delivery rules](@ajaxos/services/deliveries.py:evaluate) |
| `ajaxos/connectors/` | Talking to Procore, P6, Outbuild and CMiC |
| `ajaxos/static/` | The website: [the one HTML page](@ajaxos/static/index.html), styles, and [one script per tool](@ajaxos/static/js/app.js:VIEWS) |
| `preview/` | The [browser preview](#the-browser-preview), which runs the whole thing without a server |
| `scripts/` | Helper programs: [build the preview](@scripts/build_preview.py:build), [build this CheatSheet](@scripts/cheatsheet.py:build), [list BigQuery tables](@scripts/bigquery_schema.py:main) |
| `tests/` | Automatic checks that run on every change |

### The house rules

The rules every contributor follows are in [CLAUDE.md](@CLAUDE.md). The important ones, in plain words:

- **Money is stored in cents**, never as decimals, so sums never come out a penny off. Durations are in
  **working days**.
- **Every business rule has an ID** (like E1 or R05) and a test. The [rules chapter](#every-business-rule-by-id)
  lists them all.
- **Every route has a guard**, and every change is written to [the audit trail](@ajaxos/api/common.py:audit).
- **Never guess a number** that should come from a source record or a published formula.
- **The database only grows**: new columns get a default and are added by
  [add_missing_columns](@ajaxos/db.py:add_missing_columns); nothing is renamed or dropped.
- **No real project data in the repository**: it's public, so the demo data is made up.
