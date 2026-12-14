<!-- summary: the one page, the address bar, the shell, and the building blocks every tool page uses -->
## The website's frame

The whole website is [one HTML page](@ajaxos/static/index.html). It loads the styles and starts
[app.js](@ajaxos/static/js/app.js:boot). Nothing is "built" or "compiled": the browser runs the script files as
they are. There are no outside libraries and nothing is fetched from the internet, which keeps it fast and safe.

### Pages without page loads

When you click a link like `#/p/12/submittals`, the browser doesn't load a new page. The
[router](@ajaxos/static/js/core/router.js:parseRoute) reads the part after `#`, and [route](@ajaxos/static/js/app.js:route)
loads that tool's script from the [VIEWS](@ajaxos/static/js/app.js:VIEWS) list and asks it to draw itself. Back and
forward buttons work for free. Links are made with [projectLink](@ajaxos/static/js/core/router.js:projectLink) and
[companyLink](@ajaxos/static/js/core/router.js:companyLink). [setQuery](@ajaxos/static/js/core/router.js:setQuery)
changes the part after `?` (like which RFI is open) without redrawing, so you can share a link to exactly what you see.

Every tool page is a module with a `render(ctx)` function. `ctx` tells it the page element to draw into, the
project, the tool, and `isCurrent()`, which says whether you've already clicked somewhere else while it was loading.

### What the website remembers

The [store](@ajaxos/static/js/core/store.js) is a notebook every page can read. After sign-in,
[loadSession](@ajaxos/static/js/core/store.js:loadSession) fetches who you are, your tools menu, your projects and
your saved preferences in one go. [can](@ajaxos/static/js/core/store.js:can) answers "may I do this?" so pages can
hide buttons you can't use (the server checks again anyway).

**Preferences** are how AjaxOS is customizable: your pinned tools, dashboard layout, table columns, theme, filters.
A page calls [setPref](@ajaxos/static/js/core/store.js:setPref); the change shows at once and is saved to the server
a moment later (so dragging something doesn't send a request per pixel). On the server they're
[Preference](@ajaxos/models.py:Preference) rows saved by [put_pref](@ajaxos/api/meta.py:put_pref), so they follow you to
another computer.

### Talking to the server

Pages never call the network directly. They use [api.get / post / put](@ajaxos/static/js/core/api.js:request), which
adds the safety header and the cookie, turns errors into readable messages ([ApiError](@ajaxos/static/js/core/api.js:ApiError)),
and sends you to the sign-in page if your session ran out. In the browser preview, the same calls are handed to the
Python app running inside the page by [previewRequest](@ajaxos/static/js/core/api.js:previewRequest).

### Drawing HTML safely

Every page writes its HTML with the [html template](@ajaxos/static/js/core/dom.js:html). Anything put inside it with
`${...}` is [escaped](@ajaxos/static/js/core/dom.js:esc): `<` becomes `&lt;` and so on, so a subject like
`<script>` shows as text and can never run. Markup we wrote ourselves (icons) is marked safe with
[raw](@ajaxos/static/js/core/dom.js:raw). The same file has the number and date formatters every page uses:
[money](@ajaxos/static/js/core/dom.js:money), [pct](@ajaxos/static/js/core/dom.js:pct),
[dateLong](@ajaxos/static/js/core/dom.js:dateLong), [timeAgo](@ajaxos/static/js/core/dom.js:timeAgo) and friends.
Dates are read as local dates by [parseDate](@ajaxos/static/js/core/dom.js:parseDate), so "Dec 1" never shows as
"Nov 30" because of time zones.

### The shell: top bar and rail

The frame that stays put while pages change is drawn by [buildShell](@ajaxos/static/js/shell/shell.js:buildShell):

- **Top bar:** the company and [project switcher](@ajaxos/static/js/shell/shell.js:projectMenu), the
  [Tools menu](@ajaxos/static/js/shell/shell.js:toolMenu) (star a tool to pin it), [search](@ajaxos/static/js/shell/shell.js:openPalette)
  (press `/` or Ctrl+K; it searches with [the search route](@ajaxos/api/meta.py:search)),
  [notifications](@ajaxos/static/js/shell/shell.js:notesMenu), the [help menu](@ajaxos/static/js/shell/shell.js:helpMenu)
  and [your account menu](@ajaxos/static/js/shell/shell.js:userMenu) (dark or light theme, compact rows, reset pinned tools).
- **Rail (left):** your [pinned tools](@ajaxos/static/js/shell/shell.js:pins), drawn by
  [renderRail](@ajaxos/static/js/shell/shell.js:renderRail). Drag them into any order or collapse the rail for more room.

### Building blocks every page shares

- **Page header:** [pageHead](@ajaxos/static/js/shell/page.js:pageHead) draws the breadcrumbs, title, the "where this data
  comes from" tag, the page's buttons, and the book button that opens [the page's chapter here](@ajaxos/static/js/shell/page.js:howItWorks).
- **Tables:** [DataTable](@ajaxos/static/js/ui/table.js:DataTable) gives every register search,
  [filters](@ajaxos/static/js/ui/table.js:DataTable.filterMenu), group-by, sorting and a
  [column chooser](@ajaxos/static/js/ui/table.js:DataTable.columnMenu), remembered per person.
- **Pop-ups:** [openModal](@ajaxos/static/js/ui/overlay.js:openModal) (dialogs), [openDrawer](@ajaxos/static/js/ui/overlay.js:openDrawer)
  (the panel that slides in from the right), [toast](@ajaxos/static/js/ui/overlay.js:toast) (short messages),
  [popover](@ajaxos/static/js/ui/overlay.js:popover) and [menu](@ajaxos/static/js/ui/overlay.js:menu) (drop-downs),
  [confirmDialog](@ajaxos/static/js/ui/overlay.js:confirmDialog) ("are you sure?").
- **Forms:** [formModal](@ajaxos/static/js/ui/form.js:formModal) builds a form dialog from a list of fields, checks
  required ones, and shows the server's message if it says no.
- **Charts:** small home-made SVG charts: [lineChart](@ajaxos/static/js/ui/charts.js:lineChart),
  [barChart](@ajaxos/static/js/ui/charts.js:barChart), [sparkline](@ajaxos/static/js/ui/charts.js:sparkline). Series
  colours are colour-blind safe.
- **Drag and drop:** [sortable](@ajaxos/static/js/ui/dnd.js:sortable) lets you reorder pinned tools, dashboard widgets
  and table columns with a mouse, finger or keyboard.
- **Downloads:** [downloadFile](@ajaxos/static/js/ui/overlay.js:downloadFile) and [toCsv](@ajaxos/static/js/ui/overlay.js:toCsv)
  for exports; [printPage](@ajaxos/static/js/ui/overlay.js:printPage) for printing.
- **Icons:** drawn from [icons.js](@scripts/vendor_icons.py:main), a copy of the Lucide icon set made by a script so
  nothing is fetched from the internet.

### Looks: colours that mean something

Every colour, size and font is a "token" in [tokens.css](@ajaxos/static/css/tokens.css), so changing the Ajax blue in one
place changes it everywhere, and the dark theme simply swaps the tokens. Colours carry meaning across the whole site: red is
critical or overdue, amber is at risk, green is passed. The rest of the styles build up in layers:
[base.css](@ajaxos/static/css/base.css), [shell.css](@ajaxos/static/css/shell.css), [components.css](@ajaxos/static/css/components.css)
and [views.css](@ajaxos/static/css/views.css). The full design rules are in [DESIGN.md](@docs/DESIGN.md).
