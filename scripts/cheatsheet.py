"""Build the CheatSheet: the plain-English guide to every part of AjaxOS, linked line-by-line to the code.

ELI5: people write the explanations in docs/cheatsheet/*.md, one chapter per file. When they
want to point at code they don't paste a GitHub address with line numbers (those go stale the
moment someone edits the file) - they name the thing instead:

    the [gate](@ajaxos/registry.py:gate_open) checks your email

This script finds `gate_open` in that file, works out which lines it is on today, and writes:

  CheatSheet.md                   for GitHub: contents, chapters, and every link turned into
                                  `ajaxos/registry.py#L140-L152` so clicking opens those exact lines
  ajaxos/static/cheatsheet.json   for the CheatSheet page inside AjaxOS, which shows the
                                  explanation and the code side by side (no tab switching)

It also reads every function's own comment (Python docstrings, JS `/** */` or `//` lines just
above it) and lists them all in the "Every function" chapter, so the CheatSheet covers every
function even where nobody wrote a chapter paragraph about it.

Reference forms inside (...) links:
    @path                   the whole file
    @path:name              a function, class, method (Class.method), nested function (outer.inner)
                            or module-level constant
    @path:"some text"       the first line containing that text (and its block, if it opens one)
    #anchor                 another heading in the CheatSheet (GitHub-style anchor)

Usage:
    python scripts/cheatsheet.py            rebuild both files
    python scripts/cheatsheet.py --check    fail if either file is out of date (the tests run this)
    python scripts/cheatsheet.py --missing  list functions that still have no explanation
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "cheatsheet"
OUT_MD = ROOT / "CheatSheet.md"
OUT_JSON = ROOT / "ajaxos" / "static" / "cheatsheet.json"
REPO_URL = "https://github.com/AjaxAgents/AjaxOS"
BRANCH = "main"

# Which files the CheatSheet covers: shared with the server's code viewer (ajaxos/api/cheatsheet.py) so they agree.
sys.path.insert(0, str(ROOT))
from ajaxos.api.cheatsheet import CODE_GLOBS, OTHER_GLOBS, SKIP  # noqa: E402


@dataclass
class Symbol:
    """One named piece of code: where it is (lines `start`..`end`) and its own explanation."""
    path: str
    name: str
    kind: str  # function | method | class | constant
    start: int
    end: int
    doc: str = ""
    route: str = ""  # "GET /api/..." for API handlers
    required: bool = True  # must it have an explanation? (tests and tiny inner helpers needn't)


# --------------------------------------------------------------------------- reading Python

def _first_paragraph(text: str) -> str:
    """The first paragraph of a comment, on one line - the bit the function index shows."""
    para = re.split(r"\n\s*\n", text.strip(), maxsplit=1)[0]
    return re.sub(r"\s+", " ", para).strip()


def _comment_above(lines: list[str], index: int, marker: str) -> str:
    """The comment lines directly above line `index` (0-based), e.g. the `#` lines over a constant."""
    out: list[str] = []
    i = index - 1
    while i >= 0 and lines[i].strip().startswith(marker):
        text = lines[i].strip()[len(marker):].strip().strip("=-*/ ")
        if text:
            out.insert(0, text)
        i -= 1
    return " ".join(out)


def python_symbols(rel: str, text: str) -> list[Symbol]:
    """Every function, method, class and module-level constant in a Python file, with its docstring."""
    tree = ast.parse(text)
    lines = text.split("\n")
    is_test = rel.startswith("tests/")
    prefix = ""
    for node in tree.body:  # FastAPI routers: router = APIRouter(prefix="/api/...")
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            for kw in node.value.keywords:
                if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                    prefix = kw.value.value
    out: list[Symbol] = []

    def route_of(fn: ast.AST) -> str:
        """If a function is an API route (@router.get(...)), its method and full address, e.g. 'GET /api/cmic/jobs'."""
        for d in getattr(fn, "decorator_list", []):
            if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in ("get", "post", "put", "patch", "delete") \
                    and d.args and isinstance(d.args[0], ast.Constant):
                return f"{d.func.attr.upper()} {prefix}{d.args[0].value}"
        return ""

    def visit(body: list[ast.stmt], owner: str, in_class: bool) -> None:
        """Walk a block of code, recording each function, class and method (with nested ones named outer.inner) and
        module-level constants."""
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = (node.decorator_list[0].lineno if node.decorator_list else node.lineno)
                name = f"{owner}.{node.name}" if owner else node.name
                kind = "class" if isinstance(node, ast.ClassDef) else ("method" if in_class else "function")
                doc = ast.get_docstring(node) or ""
                if not doc and is_test and node.name.startswith("test_"):
                    doc = "Checks that " + node.name[5:].replace("_", " ") + "."
                out.append(Symbol(rel, name, kind, start, node.end_lineno or node.lineno, _first_paragraph(doc), route_of(node),
                                  required=not is_test))
                visit(node.body, name, isinstance(node, ast.ClassDef))
            elif not owner and isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    if isinstance(t, ast.Name) and t.id != "__all__":
                        trailing = lines[node.lineno - 1].split("  # ", 1)
                        doc = _comment_above(lines, node.lineno - 1, "#") or (trailing[1].strip() if len(trailing) > 1 else "")
                        out.append(Symbol(rel, t.id, "constant", node.lineno, node.end_lineno or node.lineno, doc, required=False))

    visit(tree.body, "", False)
    return out


# --------------------------------------------------------------------------- reading JavaScript

JS_FUNC = re.compile(r"^(?P<ind>\s*)(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(?P<name>[A-Za-z_$][\w$]*)\s*\(")
JS_CLASS = re.compile(r"^(?P<ind>\s*)(?:export\s+)?class\s+(?P<name>[A-Za-z_$][\w$]*)")
JS_ARROW = re.compile(r"^(?P<ind>\s*)(?:export\s+)?(?:const|let)\s+(?P<name>[A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^()]*(?:\([^()]*\)[^()]*)*\)|[A-Za-z_$][\w$]*)\s*=>")
JS_CONST = re.compile(r"^(?:export\s+)?(?:const|let)\s+(?P<name>[A-Za-z_$][\w$]*)\s*=(?!=)")
JS_METHOD = re.compile(r"^(?P<ind>\s+)(?:static\s+)?(?:async\s+)?(?P<name>[A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{")
JS_KEYWORDS = {"if", "for", "while", "switch", "catch", "function", "return", "else", "do", "try", "with"}


def js_block_end(lines: list[str], start: int, braced: bool) -> int:
    """The last line (0-based) of the statement starting on line `start`.

    ELI5: count brackets until they balance again, skipping over text in quotes, `template ${strings}`,
    comments and /regex/ literals (they may contain brackets or quotes that don't count).
    `braced`: a function/class body - stop at its closing }. Otherwise stop at the end of the statement."""
    depth = 0
    opened = False
    stack: list[str] = []  # modes: "'", '"', "`", "${" (code inside a template), "/*", "re", "re["
    tpl_depth: list[int] = []  # the bracket depth at each open ${, so we know which } closes it
    last = ""  # last significant character outside strings/comments
    i = start
    while i < len(lines):
        line = lines[i] + "\n"
        j = 0
        while j < len(line):
            ch = line[j]
            mode = stack[-1] if stack else ""
            if mode in ("'", '"'):
                if ch == "\\":
                    j += 2
                    continue
                if ch == mode or ch == "\n":
                    stack.pop()
                    last = "x"
            elif mode == "`":
                if ch == "\\":
                    j += 2
                    continue
                if ch == "`":
                    stack.pop()
                    last = "x"
                elif ch == "$" and line[j + 1:j + 2] == "{":
                    stack.append("${")
                    tpl_depth.append(depth)
                    j += 1
            elif mode == "/*":
                if ch == "*" and line[j + 1:j + 2] == "/":
                    stack.pop()
                    j += 1
            elif mode == "re":
                if ch == "\\":
                    j += 2
                    continue
                if ch == "[":
                    stack.append("re[")
                elif ch == "/" or ch == "\n":
                    stack.pop()
                    last = "x"
            elif mode == "re[":
                if ch == "\\":
                    j += 2
                    continue
                if ch == "]":
                    stack.pop()
            else:  # code (top level, or inside ${ })
                if ch in "'\"`":
                    stack.append(ch)
                elif ch == "/" and line[j + 1:j + 2] == "/":
                    break  # line comment: skip the rest of the line
                elif ch == "/" and line[j + 1:j + 2] == "*":
                    stack.append("/*")
                    j += 1
                elif ch == "/" and (last == "" or last in "(,=:[!&|?{};+-*%<>~^" or re.search(r"\b(return|typeof|in|of)\s*$", line[:j])):
                    stack.append("re")
                elif ch in "([{":
                    depth += 1
                    opened = True
                    last = ch
                elif ch in ")]}":
                    if mode == "${" and ch == "}" and depth == tpl_depth[-1]:
                        stack.pop()
                        tpl_depth.pop()
                        last = "x"
                    else:
                        depth -= 1
                        last = ch
                        if braced and depth == 0 and opened and ch == "}":
                            return i
                elif ch == ";" and depth == 0 and not stack and opened and not braced:
                    return i
                elif ch == ";" and depth == 0 and not stack and not braced:
                    return i
                elif ch == "\n" and depth == 0 and not stack and not braced and opened:
                    nxt = next((x.strip() for x in lines[i + 1:] if x.strip()), "")
                    if last not in "=,(+-*/&|?:" and not nxt.startswith((".", "?", ":", "+", "-", "*", "&&", "||", ")", "]", "}")):
                        return i
                elif not ch.isspace():
                    last = ch
            j += 1
        i += 1
    return len(lines) - 1


def _js_doc(lines: list[str], index: int) -> str:
    """The comment just above line `index`: a /** ... */ block, or // lines. Falls back to a trailing // on the line itself."""
    i = index - 1
    if i >= 0 and lines[i].strip().endswith("*/"):
        block: list[str] = []
        while i >= 0:
            block.insert(0, lines[i])
            if lines[i].strip().startswith("/*"):
                break
            i -= 1
        body = "\n".join(block).strip()
        body = re.sub(r"^/\*\*?|\*/$", "", body).strip()
        text = "\n".join(re.sub(r"^\s*\*\s?", "", ln) for ln in body.split("\n"))
        return _first_paragraph(re.sub(r"^\s*@\w+.*$", "", text, flags=re.M))
    above = _comment_above(lines, index, "//")
    if above:
        return re.sub(r"\s+", " ", above).strip()
    m = re.search(r"//\s*(.+)$", lines[index])
    return m.group(1).strip() if m and not lines[index].strip().startswith("//") else ""


def js_symbols(rel: str, text: str) -> list[Symbol]:
    """Every function, class, method and top-level constant in a JS file, with the comment above it."""
    lines = text.split("\n")
    out: list[Symbol] = []
    tops: list[Symbol] = []  # top-level symbols, to name nested ones "outer.inner"
    classes: list[Symbol] = []
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith(("//", "*", "/*")):
            continue
        m = JS_FUNC.match(line) or JS_CLASS.match(line)
        arrow = JS_ARROW.match(line)
        kind = ""
        if m:
            kind = "class" if line.lstrip().startswith(("class", "export class")) else "function"
            ind, name = m.group("ind"), m.group("name")
        elif arrow:
            kind, ind, name = "function", arrow.group("ind"), arrow.group("name")
        else:
            c = JS_CONST.match(line)
            klass = next((k for k in classes if k.start - 1 < i <= k.end - 1), None)
            meth = JS_METHOD.match(line)
            if c:
                kind, ind, name = "constant", "", c.group("name")
            elif klass and meth and meth.group("name") not in JS_KEYWORDS and len(meth.group("ind")) == 2:
                kind, ind, name = "method", meth.group("ind"), f"{klass.name}.{meth.group('name')}"
            else:
                continue
        braced = kind in ("class", "method") or (kind == "function" and not arrow)
        end = js_block_end(lines, i, braced)
        if arrow and kind == "function":
            end = max(end, i)
        doc = _js_doc(lines, i)
        nested = bool(ind) and kind != "method"
        if nested:
            outer = next((t for t in tops if t.start - 1 < i <= t.end - 1), None)
            if outer is None:
                continue
            name = f"{outer.name}.{name}"
        sym = Symbol(rel, name, kind, i + 1, end + 1, doc,
                     required=kind in ("class", "method") or (kind == "function" and (not nested or not arrow)))
        if kind == "constant":
            sym.required = False
        if nested and arrow and not doc:
            continue  # small inner helpers are listed only when someone explained them
        out.append(sym)
        if not ind:
            tops.append(sym)
        if kind == "class":
            classes.append(sym)
    return out


def file_summary(rel: str, text: str) -> str:
    """A file's opening comment, first paragraph (plus its ELI5 paragraph): what the whole file is for."""
    if rel.endswith(".py"):
        try:
            return _first_paragraph(ast.get_docstring(ast.parse(text)) or "")
        except SyntaxError:
            return ""
    if rel.endswith(".md"):
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("#", "<!--", "|", "```"))]
        return re.sub(r"\s+", " ", paras[0]) if paras else ""
    out: list[str] = []
    block = False
    for ln in text.split("\n")[:60]:
        s = ln.strip()
        if block:
            end = re.search(r"\*/|-->", s)
            out.append(re.sub(r"^\*+\s?", "", s[:end.start()] if end else s))
            if end:
                break
            continue
        if s.startswith(("/*", "<!--")):
            body = s[2:] if s.startswith("/*") else s[4:]
            end = re.search(r"\*/|-->", body)
            out.append(body[:end.start()] if end else body)
            if end:
                break
            block = True
        elif s.startswith("#!") or s.lower().startswith(("<!doctype", "@echo")):
            continue
        elif s.startswith(("//", "#", "REM", "::")):
            out.append(re.sub(r"^(//+|#+|REM\b|::)\s?", "", s))
        elif not s and not out:
            continue
        else:
            break
    lines = ["" if not x.strip("=-*/# ") else x.strip() for x in out]
    joined = "\n".join(lines).strip()
    first = _first_paragraph(joined)
    eli5 = re.search(r"ELI5:(.*?)(?:\n\s*\n|$)", joined, flags=re.S)
    return re.sub(r"\s+", " ", f"{first} {eli5.group(1)}" if eli5 and "ELI5" not in first else first).strip()


# --------------------------------------------------------------------------- the code base

class Code:
    """Every indexed file's text and symbols, and how to turn a reference into line numbers."""

    def __init__(self) -> None:
        """Read every file the CheatSheet indexes and find the named pieces in each."""
        self.text: dict[str, str] = {}
        self.symbols: dict[str, list[Symbol]] = {}
        for pattern in CODE_GLOBS:
            for p in sorted(ROOT.glob(pattern)):
                rel = p.relative_to(ROOT).as_posix()
                if rel in SKIP or "/build/" in f"/{rel}" or rel in self.text:
                    continue
                self.text[rel] = p.read_text(encoding="utf-8")
                self.symbols[rel] = python_symbols(rel, self.text[rel]) if rel.endswith(".py") else js_symbols(rel, self.text[rel])
        for pattern in OTHER_GLOBS:
            for p in sorted(ROOT.glob(pattern)):
                rel = p.relative_to(ROOT).as_posix()
                if rel not in self.text and rel != OUT_MD.name and p.is_file():
                    self.text[rel] = p.read_text(encoding="utf-8")
                    self.symbols[rel] = []

    def resolve(self, ref: str) -> dict:
        """'path', 'path:name' or 'path:"text"' -> {path, start, end, name}. Raises ValueError if it doesn't exist."""
        path, _, what = ref.partition(":")
        if path not in self.text:
            raise ValueError(f"no such file: {path}")
        lines = self.text[path].split("\n")
        if not what:  # the whole file: no lines to light up
            return {"path": path, "start": 0, "end": 0, "name": ""}
        if what.startswith('"') and what.endswith('"'):
            needle = what[1:-1]
            for i, ln in enumerate(lines):
                if needle in ln:
                    end = i
                    if ln.rstrip().endswith(("{", "(", "[")) and not path.endswith(".py"):
                        end = js_block_end(lines, i, ln.rstrip().endswith("{"))
                    elif ln.rstrip().endswith(("(", "[", "{")):
                        depth, end = 0, i
                        for k in range(i, len(lines)):
                            depth += sum(lines[k].count(c) for c in "([{") - sum(lines[k].count(c) for c in ")]}")
                            if depth <= 0:
                                end = k
                                break
                    return {"path": path, "start": i + 1, "end": end + 1, "name": needle}
            raise ValueError(f'text not found in {path}: "{needle}"')
        hits = [s for s in self.symbols[path] if s.name == what] or [s for s in self.symbols[path] if s.name.endswith("." + what)]
        if len(hits) != 1:
            raise ValueError(f"{'no' if not hits else 'more than one'} symbol '{what}' in {path}"
                             + (f" ({', '.join(h.name for h in hits)})" if hits else ""))
        s = hits[0]
        return {"path": path, "start": s.start, "end": s.end, "name": s.name}

    def missing(self) -> list[Symbol]:
        """Functions, methods and classes that must have an explanation but don't."""
        return [s for syms in self.symbols.values() for s in syms if s.required and not s.doc]


def github_link(r: dict) -> str:
    """The relative link GitHub turns into 'open this file at these lines'."""
    if not r["start"]:
        return r["path"]
    return f"{r['path']}#L{r['start']}" + (f"-L{r['end']}" if r["end"] > r["start"] else "")


# --------------------------------------------------------------------------- reading the chapters

def slug(text: str) -> str:
    """GitHub's heading anchor: lower case, punctuation dropped, spaces become hyphens."""
    return re.sub(r"[^\w\- ]", "", plain(text).strip().lower()).replace(" ", "-")


def plain(text: str) -> str:
    """Markdown inline text without the markup (for anchors and the contents)."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[`*]", "", text)


INLINE = re.compile(r"`(?P<code>[^`]+)`|\*\*(?P<bold>.+?)\*\*|(?<![\w*])\*(?P<em>[^*\s][^*]*?)\*(?![\w*])|\[(?P<text>(?:[^\]`]|`[^`]*`)+)\]\((?P<href>[^)\s]+)\)")


def inline(text: str, code: Code, anchors: set[str], errors: list[str]) -> list:
    """Markdown inline text -> a list the CheatSheet page draws safely: strings, and {b|i|c|a: ...} pieces."""
    out: list = []
    pos = 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            out.append(text[pos:m.start()])
        if m.group("code") is not None:
            out.append({"c": m.group("code")})
        elif m.group("bold") is not None:
            out.append({"b": inline(m.group("bold"), code, anchors, errors)})
        elif m.group("em") is not None:
            out.append({"i": inline(m.group("em"), code, anchors, errors)})
        else:
            href = m.group("href")
            piece: dict = {"a": inline(m.group("text"), code, anchors, errors)}
            if href.startswith("@"):
                try:
                    piece["code"] = code.resolve(href[1:])
                except ValueError as e:
                    errors.append(f"{href}: {e}")
            elif href.startswith("#"):
                piece["go"] = href[1:]
                if href[1:] not in anchors:
                    errors.append(f"{href}: no heading with that anchor")
            elif href.startswith(("https://", "http://")):
                piece["url"] = href
            else:
                errors.append(f"{href}: links are @code, #heading or https:// addresses")
            out.append(piece)
        pos = m.end()
    if pos < len(text):
        out.append(text[pos:])
    return out


def to_github(text: str, code: Code) -> str:
    """Turn (@ref) links into GitHub line links; leave everything else as written."""
    def sub(m: re.Match) -> str:
        """Replace one (@ref) with its GitHub line link; leave it alone if it can't be found (build() reports it)."""
        try:
            return f"]({github_link(code.resolve(m.group(1)))})"
        except ValueError:
            return m.group(0)
    return re.sub(r"\]\(@([^)\s]+)\)", sub, text)


@dataclass
class Chapter:
    """One docs/cheatsheet/*.md file: its title, the tools it explains, and its text."""
    file: str
    title: str
    anchor: str
    body: str
    tools: list[str] = field(default_factory=list)
    summary: str = ""
    sections: list[dict] = field(default_factory=list)


def read_chapters() -> list[Chapter]:
    """Load docs/cheatsheet/*.md in file-name order. Each starts with '## Title' and may carry
    <!-- tools: a, b --> (which AjaxOS pages open this chapter) and <!-- summary: ... --> lines."""
    chapters: list[Chapter] = []
    for p in sorted(SRC.glob("*.md")):
        text = p.read_text(encoding="utf-8")
        head, sep, rest = text.partition("\n## ")  # metadata lines sit above the chapter's first heading
        meta = dict(re.findall(r"<!--\s*(\w+):\s*(.*?)\s*-->", head))
        body = (re.sub(r"<!--.*?-->", "", head, flags=re.S).strip() + "\n## " + rest if sep else text).strip()
        first = re.match(r"##\s+(.+)", body)
        if not first:
            raise SystemExit(f"{p.name}: a chapter must start with '## Title'")
        chapters.append(Chapter(p.name, first.group(1).strip(), "", body,
                                [t.strip() for t in meta.get("tools", "").split(",") if t.strip()], meta.get("summary", "")))
    return chapters


def blocks(body: str, code: Code, anchors: set[str], errors: list[str]) -> list[dict]:
    """A chapter's markdown -> blocks: heading, p, ul, ol, table, note, code."""
    out: list[dict] = []
    lines = body.split("\n")
    i = 0
    il = lambda t: inline(t, code, anchors, errors)  # noqa: E731
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            lang = s[3:].strip()
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            out.append({"t": "code", "lang": lang, "text": "\n".join(lines[i + 1:j])})
            i = j + 1
            continue
        h = re.match(r"(#{2,4})\s+(.+)", s)
        if h:
            out.append({"t": "h", "level": len(h.group(1)), "inl": il(h.group(2)), "anchor": "", "text": plain(h.group(2))})
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append({"t": "note", "inl": il(" ".join(buf))})
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append([il(c) for c in cells])
                i += 1
            out.append({"t": "table", "head": rows[0], "rows": rows[1:]})
            continue
        lm = re.match(r"(-|\*|\d+\.)\s+(.*)", s)
        if lm:
            ordered = lm.group(1)[0].isdigit()
            items: list[str] = []
            while i < len(lines):
                cur = lines[i]
                m2 = re.match(r"\s*(-|\*|\d+\.)\s+(.*)", cur)
                if m2 and (m2.group(1)[0].isdigit()) == ordered and not cur.startswith("    "):
                    items.append(m2.group(2))
                elif cur.strip() and cur.startswith((" ", "\t")) and items:
                    items[-1] += " " + cur.strip()
                else:
                    break
                i += 1
            out.append({"t": "ol" if ordered else "ul", "items": [il(x) for x in items]})
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#{2,4}\s|```|>|\||(-|\*|\d+\.)\s)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append({"t": "p", "inl": il(" ".join(buf))})
    return out


# --------------------------------------------------------------------------- building

INTRO = """# AjaxOS CheatSheet

Every part of AjaxOS explained like you're five, with links straight to the code it's talking about.
Click any underlined word to open the exact lines it describes.

> **Reading this inside AjaxOS is easier:** open **CheatSheet** from the Tools menu (or press the book
> button at the top of any page). The explanation sits on the left and the code it points at opens on the right,
> with the lines lit up, so you never juggle two tabs.

This file is generated. To change it, edit the chapters in [docs/cheatsheet](docs/cheatsheet) and run
`python scripts/cheatsheet.py`. Line links are worked out fresh each time, so they always point at today's code.
"""


def build(code: Code | None = None) -> tuple[str, dict, list[str]]:
    """Everything the two output files hold, plus any broken references."""
    code = code or Code()
    chapters = read_chapters()
    errors: list[str] = []
    # Anchors first, so chapters can link to each other's headings (GitHub numbers repeats: x, x-1, x-2).
    seen: dict[str, int] = {"contents": 1}
    anchors: set[str] = {"contents", "every-function", "every-file"}

    def unique(text: str) -> str:
        """A heading's anchor, numbered like GitHub does when the same heading appears twice."""
        base = slug(text)
        n = seen.get(base, 0)
        seen[base] = n + 1
        a = base if n == 0 else f"{base}-{n}"
        anchors.add(a)
        return a

    for ch in chapters:
        prose = re.sub(r"^```.*?^```", "", ch.body, flags=re.S | re.M)  # headings inside examples don't count
        heads = re.findall(r"^(#{2,4})\s+(.+)$", prose, flags=re.M)
        ch.sections = [{"level": len(h), "title": plain(t.strip()), "anchor": unique(t.strip())} for h, t in heads]
        ch.anchor = ch.sections[0]["anchor"]
    unique("Every file")
    unique("Every function")

    json_chapters = []
    for ch in chapters:
        bl = blocks(ch.body, code, anchors, errors)
        hs = iter(ch.sections)
        for b in bl:
            if b["t"] == "h":
                b["anchor"] = next(hs)["anchor"]
        json_chapters.append({"id": ch.anchor, "file": ch.file, "title": ch.title, "tools": ch.tools, "summary": ch.summary,
                              "sections": ch.sections[1:], "blocks": bl})
    tool_ids = [t for ch in chapters for t in ch.tools]
    dupes = {t for t in tool_ids if tool_ids.count(t) > 1}
    if dupes:
        errors.append(f"tools explained by more than one chapter: {', '.join(sorted(dupes))}")

    files = sorted(code.symbols)
    index = [asdict(s) | {"required": None} for p in files for s in code.symbols[p] if s.kind != "constant" or s.doc]
    for row in index:
        row.pop("required")
    summaries = {p: file_summary(p, code.text[p]) for p in files}

    # ---- CheatSheet.md -----------------------------------------------------------------
    md = [INTRO, "## Contents", ""]
    for ch in chapters:
        md.append(f"- [{ch.title}](#{ch.anchor})" + (f": {ch.summary}" if ch.summary else ""))
        for s in ch.sections[1:]:
            md.append(f"{'  ' * (s['level'] - 2)}- [{s['title']}](#{s['anchor']})")
    md += ["- [Every file](#every-file): one line on what each file is for",
           "- [Every function](#every-function): each function's own explanation, linked to its code", ""]
    for ch in chapters:
        md += [to_github(ch.body, code), "", "[Back to contents](#contents)", ""]
    md += ["## Every file", "", "What each file is for, in its own words (the comment at the top of the file).", "",
           "| File | What it's for |", "| --- | --- |"]
    md += [f"| [{p}]({p}) | {summaries[p].replace('|', '/')} |" for p in files if summaries[p]]
    md += ["", "[Back to contents](#contents)", "", "## Every function", "",
           "Every function, method and class, with the explanation written right above it in the code. "
           "Click a name to open its lines.", ""]
    for p in files:
        rows = [s for s in code.symbols[p] if s.kind != "constant"]
        if not rows:
            continue
        md += [f"#### {p}", "", "| Name | What it does |", "| --- | --- |"]
        for s in rows:
            label = s.name + ("()" if s.kind in ("function", "method") else "")
            what = (f"`{s.route}` " if s.route else "") + (s.doc or "*No explanation yet.*")
            md.append(f"| [`{label}`]({github_link({'path': p, 'start': s.start, 'end': s.end, 'name': s.name})}) | {what.replace('|', '/')} |")
        md.append("")
    md += ["[Back to contents](#contents)", ""]
    markdown = "\n".join(md).rstrip() + "\n"

    data = {"repo": REPO_URL, "branch": BRANCH, "chapters": json_chapters, "files": files, "summaries": summaries,
            "index": index}
    return markdown, data, errors


def dump_json(data: dict) -> str:
    """Stable, compact JSON (one chapter per line keeps diffs readable)."""
    head = {k: v for k, v in data.items() if k not in ("chapters", "index")}
    parts = [json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1]]
    parts.append(',"chapters":[\n' + ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in data["chapters"]) + "\n]")
    parts.append(',"index":[\n' + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in data["index"]) + "\n]}")
    return "".join(parts) + "\n"


def main() -> int:
    """Rebuild CheatSheet.md and cheatsheet.json, or with --check fail if they're stale, or with --missing list functions
    nobody has explained yet."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="fail if CheatSheet.md or cheatsheet.json is out of date")
    ap.add_argument("--missing", action="store_true", help="list functions with no explanation yet")
    a = ap.parse_args()
    code = Code()
    if a.missing:
        gaps = code.missing()
        for s in gaps:
            print(f"{s.path}:{s.start}  {s.kind} {s.name}")
        print(f"{len(gaps)} without an explanation")
        return 1 if gaps else 0
    markdown, data, errors = build(code)
    if errors:
        print("Broken CheatSheet references:\n  " + "\n  ".join(errors))
        return 1
    body = dump_json(data)
    if a.check:
        stale = [p.name for p, want in ((OUT_MD, markdown), (OUT_JSON, body)) if not p.exists() or p.read_text(encoding="utf-8") != want]
        if stale:
            print(f"Out of date: {', '.join(stale)}. Run: python scripts/cheatsheet.py")
            return 1
        return 0
    OUT_MD.write_text(markdown, encoding="utf-8")
    OUT_JSON.write_text(body, encoding="utf-8")
    print(f"Wrote {OUT_MD.name} and {OUT_JSON.relative_to(ROOT)}: {len(data['chapters'])} chapters, {len(data['index'])} functions indexed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
