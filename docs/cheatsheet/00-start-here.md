<!-- summary: what AjaxOS is, how to read this CheatSheet, and the five words you need -->
<!-- tools: cheatsheet -->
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
  [ajaxos/static](@ajaxos/static/index.html).
- **The server** (or "the backend") is the program that holds the data and answers the website's questions. It
  starts in [main.py](@ajaxos/main.py:create_app).
- **The API** is the list of questions the website may ask the server, like "give me project 12's RFIs". Each
  question is a **route**, for example [the RFI list](@ajaxos/api/pm.py:list_rfis).
- **The database** is where everything is stored, in tables like a spreadsheet. Every table is described in
  [models.py](@ajaxos/models.py).
- **A connector** is how AjaxOS talks to another company's system (Procore, P6, CMiC). They live in
  [ajaxos/connectors](@ajaxos/connectors/base.py:Connector).

### Keeping this CheatSheet alive

The chapters are plain text files in `docs/cheatsheet/`, one per topic. When someone changes AjaxOS they
update the matching chapter and run [the CheatSheet builder](@scripts/cheatsheet.py:main), which works out
fresh line numbers for every link. A [test](@tests/test_cheatsheet.py) fails if the CheatSheet is out of date,
if a link points at something that no longer exists, or if a new function has no explanation. So it can't
quietly drift away from the code. [This CheatSheet](#this-cheatsheet) has the details.
