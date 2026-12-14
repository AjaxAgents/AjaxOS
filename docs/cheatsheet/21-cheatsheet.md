<!-- summary: how this CheatSheet is written, built, checked and shown beside the code -->
## This CheatSheet

### Writing it

Each chapter is a plain text (Markdown) file in `docs/cheatsheet/`, numbered so they come out in order. A chapter starts
with `## Title`, and may say which AjaxOS pages open it with a hidden line like `<!-- tools: submittals, rfis -->`.

To link words to code, write the link with an `@` and the *name* of the code, not a line number:

```
the [gate](@ajaxos/registry.py:gate_open) checks your email
the whole [settings file](@ajaxos/config.py)
a method: [save](@ajaxos/static/js/ui/table.js:DataTable.save)
a line containing some text: [the CSP](@ajaxos/main.py:"CSP =")
another heading: [Underbilling](#underbilling)
```

Line numbers change every time someone edits a file; names don't. That's what keeps the links right.

### Building it

[The builder](@scripts/cheatsheet.py:build) reads every chapter and:

- finds each named piece of code and works out its lines today ([resolve](@scripts/cheatsheet.py:Code.resolve)). Python
  is read properly with its own parser ([python_symbols](@scripts/cheatsheet.py:python_symbols)); JavaScript is read by
  counting brackets while skipping text in quotes ([js_block_end](@scripts/cheatsheet.py:js_block_end));
- writes `CheatSheet.md` for GitHub, where each link becomes `path#L10-L20`, with a table of contents and "back to
  contents" links;
- writes `ajaxos/static/cheatsheet.json` for the page inside AjaxOS;
- lists [every file](#every-file) from the comment at its top, and [every function](#every-function) from the explanation
  written right above it in the code.

Run `python scripts/cheatsheet.py` after any change. `--missing` lists functions nobody has explained yet.

### Keeping it honest

[The CheatSheet test](@tests/test_cheatsheet.py) fails when:

- the built files are out of date (someone changed code but didn't rebuild);
- a link points at code that no longer exists, or a heading that isn't there;
- any function, method or class has no explanation comment;
- a live tool has no chapter.

### Reading it beside the code

The two-tabs problem is solved by [the CheatSheet page](@ajaxos/static/js/views/cheatsheet.js:render): the explanation on
the left, the code on the right.

- Click any word with the code mark and [showCode](@ajaxos/static/js/views/cheatsheet.js:render.showCode) opens that file with
  the lines lit up and the function's own explanation on top. Website files are read directly; other files come from the
  guarded [code viewer](@ajaxos/api/cheatsheet.py:code), which only hands out files on
  [its fixed list](@ajaxos/api/cheatsheet.py:allowed_files), matched exactly.
- The arrows (or `[` and `]`) [step](@ajaxos/static/js/views/cheatsheet.js:render.step) through every code link in order. "Walk
  through its code" on a heading starts at that section's first link.
- Code is coloured by [colour](@ajaxos/static/js/views/cheatsheet.js:colour), with comments stand out because they're the
  plain-English notes.
- The contents follow your reading, search covers headings and every function, and the address always says where you are,
  so you can share a link to an exact explanation and code view.
- The book button on every page header ([howItWorks](@ajaxos/static/js/shell/page.js:howItWorks)) opens that page's chapter.
