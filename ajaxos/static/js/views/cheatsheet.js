// ============================================================================
// CheatSheet: every part of AjaxOS explained in plain words, with the code
// it talks about open right beside the explanation.
//
// ELI5: a book on the left, the machine it describes on the right. The left
// side is the CheatSheet (written in docs/cheatsheet/, built by
// scripts/cheatsheet.py into static/cheatsheet.json - the same text as
// CheatSheet.md on GitHub). Underlined words with a </> mark are links to
// code: click one and the right side opens that file with those exact lines
// lit up, plus the function's own one-line explanation on top. "Next" and
// "Previous" walk through every code link in order, so you can read a whole
// chapter while the code follows along - no second tab.
//
// Addresses you can share: #/c/cheatsheet?tool=submittals (the chapter for a
// tool - every page's book button uses this), ?at=<heading> (a heading),
// ?code=<path>:<from>-<to> (a code view). The split between the two sides can
// be dragged and is remembered (preference "cheatsheet:split").
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw } from '../core/dom.js';
import { setQuery } from '../core/router.js';
import { getPref, setPref, state } from '../core/store.js';
import { icon } from '../ui/icons.js';
import { toast } from '../ui/overlay.js';
import { toolHref } from '../shell/shell.js';

let SHEET = null; // cheatsheet.json, kept after the first visit
const FILES = new Map(); // path -> Promise of its text (each file is fetched once)

/** Load the CheatSheet's chapters, file summaries and function index (once per visit to the site). */
async function loadSheet() {
  if (!SHEET) {
    const res = await fetch('static/cheatsheet.json', { cache: 'no-cache' });
    if (!res.ok) throw new Error('The CheatSheet file is missing. Run: python scripts/cheatsheet.py');
    SHEET = await res.json();
  }
  return SHEET;
}

/** The text of one source file: website files straight from static/, everything else from the guarded code viewer API. */
function fileText(path) {
  if (!FILES.has(path)) {
    const load = path.startsWith('ajaxos/static/')
      ? fetch(path.slice('ajaxos/'.length), { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error('not on this server'); return r.text(); })
      : api.get(`/api/cheatsheet/code?path=${encodeURIComponent(path)}`).then((r) => r.text);
    FILES.set(path, load.catch((err) => { FILES.delete(path); throw err; }));
  }
  return FILES.get(path);
}

/** A file's address on GitHub, at the given lines. */
const github = (sheet, path, start, end) => `${sheet.repo}/blob/${sheet.branch}/${path}${start ? `#L${start}${end > start ? `-L${end}` : ''}` : ''}`;

// ---------------------------------------------------------------------------- drawing the text

/** Inline pieces (text, bold, code, links) -> safe HTML. Code links carry data-code="path:from-to". */
function inl(nodes, sheet) {
  return (nodes || []).map((n) => {
    if (typeof n === 'string') return n;
    if (n.b) return html`<b>${inl(n.b, sheet)}</b>`;
    if (n.i) return html`<em>${inl(n.i, sheet)}</em>`;
    if (n.c !== undefined) return html`<code>${n.c}</code>`;
    if (n.code) {
      const { path, start, end, name } = n.code;
      return html`<a class="cs-link" href="${github(sheet, path, start, end)}" data-code="${path}:${start}-${end}" data-name="${name}"
        title="${path}${name ? ` › ${name}` : ''}${start ? ` (lines ${start}–${end})` : ' (whole file)'}">${inl(n.a, sheet)}<span class="cs-mark" aria-hidden="true">${raw(icon('code-xml', 12))}</span></a>`;
    }
    if (n.go) return html`<a href="#/c/cheatsheet?at=${n.go}" data-go="${n.go}">${inl(n.a, sheet)}</a>`;
    if (n.url) return html`<a href="${n.url}" target="_blank" rel="noopener noreferrer">${inl(n.a, sheet)}${raw(icon('external-link', 11))}</a>`;
    return inl(n.a, sheet);
  });
}

/** One block of a chapter (heading, paragraph, list, table, note, code sample) -> safe HTML. */
function block(b, sheet) {
  if (b.t === 'h') {
    const id = `cs-${encodeURIComponent(b.anchor)}`;
    const a = encodeURIComponent(b.anchor);
    if (b.level === 2) return html`<h2 class="cs-h" id="${id}" data-anchor="${a}">${inl(b.inl, sheet)}</h2>`;
    if (b.level === 3) return html`<h3 class="cs-h" id="${id}" data-anchor="${a}">${inl(b.inl, sheet)}</h3>`;
    return html`<h4 class="cs-h" id="${id}" data-anchor="${a}">${inl(b.inl, sheet)}</h4>`;
  }
  if (b.t === 'p') return html`<p>${inl(b.inl, sheet)}</p>`;
  if (b.t === 'ul') return html`<ul>${b.items.map((i) => html`<li>${inl(i, sheet)}</li>`)}</ul>`;
  if (b.t === 'ol') return html`<ol>${b.items.map((i) => html`<li>${inl(i, sheet)}</li>`)}</ol>`;
  if (b.t === 'note') return html`<div class="cs-note">${raw(icon('info', 16))}<div>${inl(b.inl, sheet)}</div></div>`;
  if (b.t === 'code') return html`<pre class="cs-sample"><code>${b.text}</code></pre>`;
  if (b.t === 'table') {
    return html`<div class="cs-table"><table class="dt"><thead><tr>${b.head.map((c) => html`<th>${inl(c, sheet)}</th>`)}</tr></thead>
      <tbody>${b.rows.map((r) => html`<tr>${r.map((c) => html`<td>${inl(c, sheet)}</td>`)}</tr>`)}</tbody></table></div>`;
  }
  return '';
}

/** The "Every file" and "Every function" chapters, drawn from the generated index rather than written by hand. */
function generated(sheet) {
  const byFile = new Map();
  sheet.index.forEach((s) => { if (!byFile.has(s.path)) byFile.set(s.path, []); byFile.get(s.path).push(s); });
  const label = (s) => s.name + (s.kind === 'function' || s.kind === 'method' ? '()' : '');
  return html`<section class="cs-chapter" data-ch="every-file">
    <h2 class="cs-h" id="cs-every-file" data-anchor="every-file">Every file</h2>
    <p>What each file is for, in its own words (the comment at the top of the file). Click one to open it.</p>
    <div class="cs-files">${sheet.files.filter((f) => sheet.summaries[f]).map((f) => html`<div class="cs-file-row">
      <a class="cs-link cs-mono" href="${github(sheet, f)}" data-code="${f}:0-0" data-name="">${f}<span class="cs-mark" aria-hidden="true">${raw(icon('code-xml', 12))}</span></a>
      <span>${sheet.summaries[f]}</span></div>`)}</div></section>
    <section class="cs-chapter" data-ch="every-function">
    <h2 class="cs-h" id="cs-every-function" data-anchor="every-function">Every function</h2>
    <p>Every function, method and class, with the explanation written right above it in the code. Type in the box to narrow the list.</p>
    <input class="input cs-fn-filter" type="search" placeholder="Filter functions: a name, a word from the explanation, or a file…" aria-label="Filter functions">
    <div class="cs-fns">${[...byFile.entries()].map(([f, syms]) => html`<section class="cs-fn-file" data-file="${f}">
      <h4 class="cs-mono">${f}</h4>${syms.filter((s) => s.kind !== 'constant').map((s) => html`<div class="cs-fn" data-text="${`${s.name} ${s.doc} ${s.route} ${f}`.toLowerCase()}">
        <a class="cs-link cs-mono" href="${github(sheet, f, s.start, s.end)}" data-code="${f}:${s.start}-${s.end}" data-name="${s.name}">${label(s)}<span class="cs-mark" aria-hidden="true">${raw(icon('code-xml', 12))}</span></a>
        <span>${s.route ? html`<code>${s.route}</code> ` : ''}${s.doc}</span></div>`)}</section>`)}</div></section>`;
}

// ---------------------------------------------------------------------------- colouring code

const KW = {
  py: 'and|as|assert|async|await|break|class|continue|def|del|elif|else|except|False|finally|for|from|global|if|import|in|is|lambda|None|nonlocal|not|or|pass|raise|return|True|try|while|with|yield',
  js: 'async|await|break|case|catch|class|const|continue|default|else|export|extends|false|finally|for|from|function|if|import|in|instanceof|let|new|null|of|return|static|switch|this|throw|true|try|typeof|undefined|var|while',
};
const LEX = {
  // Python docstrings count as comments here: they're the plain-English explanations.
  py: new RegExp(String.raw`(#[^\n]*|[rbuRBU]?"""[\s\S]*?"""|[rbuRBU]?'''[\s\S]*?''')|([rbfuRBFU]{0,2}"(?:\\.|[^"\\\n])*"|[rbfuRBFU]{0,2}'(?:\\.|[^'\\\n])*')|(@[\w.]+)|\b(${KW.py})\b|\b(\d[\d_]*(?:\.\d+)?)\b|((?<=\b(?:def|class)\s+)\w+)`, 'g'),
  js: new RegExp(String.raw`(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|(\x60(?:\\.|[^\x60\\])*\x60|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|()\b(${KW.js})\b|\b(\d+(?:\.\d+)?)\b|((?<=\b(?:function|class)\s+)[\w$]+)`, 'g'),
  css: new RegExp(String.raw`(\/\*[\s\S]*?\*\/)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|()()(-?\b\d+(?:\.\d+)?(?:px|ms|s|%|em|rem|vh|vw|fr|deg)?)\b|(--[\w-]+)`, 'g'),
  md: new RegExp(String.raw`(<!--[\s\S]*?-->)|(\x60[^\x60\n]+\x60)|()()()(^#{1,6} [^\n]*)`, 'gm'),
};
const CLS = ['', 'c', 's', 'd', 'k', 'n', 'f']; // comment, string, decorator, keyword, number, function/heading name

/** A file's text -> one safe HTML string per line, coloured by language (comments stand out: they're the ELI5 notes). */
function colour(text, path) {
  const lang = /\.py$/.test(path) ? 'py' : /\.m?js$/.test(path) ? 'js' : /\.css$/.test(path) ? 'css' : /\.md$/.test(path) ? 'md' : '';
  const pieces = []; // [class, text]
  if (LEX[lang]) {
    const re = LEX[lang];
    re.lastIndex = 0;
    let pos = 0;
    for (let m = re.exec(text); m; m = re.exec(text)) {
      if (!m[0]) { re.lastIndex++; continue; }
      if (m.index > pos) pieces.push(['', text.slice(pos, m.index)]);
      const g = m.findIndex((x, i) => i > 0 && x);
      pieces.push([CLS[g] || '', m[0]]);
      pos = m.index + m[0].length;
    }
    pieces.push(['', text.slice(pos)]);
  } else {
    pieces.push(['', text]);
  }
  const lines = [[]];
  for (const [cls, chunk] of pieces) {
    chunk.split('\n').forEach((part, i) => {
      if (i) lines.push([]);
      if (part) lines[lines.length - 1].push(cls ? html`<span class="t-${cls}">${part}</span>` : html`${part}`);
    });
  }
  if (lines.length > 1 && !lines[lines.length - 1].length) lines.pop();
  return lines.map((l) => html`${l}`);
}

// ---------------------------------------------------------------------------- the page

/**
 * Draw the CheatSheet: contents on the left, the chapters in the middle, the code side on the right (opened by clicking a
 * code word), then wire up search, stepping, resizing and the keys.
 */
export async function render(ctx) {
  const sheet = await loadSheet();
  if (!ctx.isCurrent()) return undefined;
  const q = ctx.route.query;
  const split = getPref('cheatsheet:split', 46);

  mount(ctx.main, html`<div class="page full cs-page" style="--cs-code-w:${split}%">
    <header class="cs-top">
      <div class="cs-title">${raw(icon('book-marked', 22))}<div><h1>CheatSheet</h1>
        <div class="small muted">How every part of AjaxOS works, in plain words. Click any ${raw(icon('code-xml', 12))} word to see its code beside it.</div></div></div>
      <div class="cs-search"><div class="search-box">${raw(icon('search', 15))}<input class="input" type="search" data-search placeholder="Search the CheatSheet…" aria-label="Search the CheatSheet" autocomplete="off"></div>
        <div class="cs-results" data-results hidden></div></div>
      <button class="btn cs-toc-btn" data-act="toc">${raw(icon('list-tree', 16))}Contents</button>
      <a class="btn btn-ghost" href="${sheet.repo}/blob/${sheet.branch}/CheatSheet.md" target="_blank" rel="noopener noreferrer">${raw(icon('external-link', 15))}On GitHub</a>
    </header>
    <div class="cs-body" data-code-open="false">
      <nav class="cs-toc" aria-label="CheatSheet contents">
        <div class="cs-toc-head small muted">Contents</div>
        ${sheet.chapters.map((c) => html`<div class="cs-toc-ch" data-ch="${c.id}"><a href="#/c/cheatsheet?at=${c.id}" data-go="${c.id}">${c.title}</a>
          ${c.sections.filter((s) => s.level === 3).length ? html`<div class="cs-toc-secs">${c.sections.filter((s) => s.level === 3).map((s) => html`<a href="#/c/cheatsheet?at=${s.anchor}" data-go="${s.anchor}">${s.title}</a>`)}</div>` : ''}</div>`)}
        <div class="cs-toc-ch" data-ch="every-file"><a href="#/c/cheatsheet?at=every-file" data-go="every-file">Every file</a></div>
        <div class="cs-toc-ch" data-ch="every-function"><a href="#/c/cheatsheet?at=every-function" data-go="every-function">Every function</a></div>
      </nav>
      <article class="cs-read" data-read tabindex="-1">
        ${sheet.chapters.map((c) => html`<section class="cs-chapter" data-ch="${c.id}">${c.blocks.map((b) => block(b, sheet))}
          ${c.tools.length ? html`<div class="cs-open-tools">${c.tools.map((id) => state.toolsById[id]).filter((t) => t && t.permission !== 'none' && t.status === 'live')
            .map((t) => html`<a class="btn btn-sm" href="${toolHref(t)}">${raw(icon(t.icon, 14))}Open ${t.name}</a>`)}</div>` : ''}</section>`)}
        ${generated(sheet)}
      </article>
      <div class="cs-gutter" data-gutter role="separator" aria-orientation="vertical" aria-label="Drag to resize the code side" tabindex="0"></div>
      <aside class="cs-code" aria-label="Code">
        <div class="cs-code-head">
          <div class="cs-code-where">${raw(icon('file-code', 16))}<span data-where></span></div>
          <div class="cs-code-nav">
            <button class="cs-cbtn" data-act="prev" aria-label="Previous code link" data-tip="Previous ( [ )">${raw(icon('arrow-left', 16))}</button>
            <span class="cs-step" data-step></span>
            <button class="cs-cbtn" data-act="next" aria-label="Next code link" data-tip="Next ( ] )">${raw(icon('arrow-right', 16))}</button>
            <a class="cs-cbtn" data-gh target="_blank" rel="noopener noreferrer" aria-label="Open on GitHub" data-tip="Open on GitHub">${raw(icon('external-link', 15))}</a>
            <button class="cs-cbtn" data-act="close" aria-label="Close the code" data-tip="Close (Esc)">${raw(icon('x', 16))}</button>
          </div>
        </div>
        <div class="cs-code-doc" data-doc></div>
        <div class="cs-src" data-src tabindex="0" aria-label="Source code"></div>
      </aside>
    </div>
  </div>`);

  const page = ctx.main.querySelector('.cs-page');
  const body = page.querySelector('.cs-body');
  const read = page.querySelector('[data-read]');
  const src = page.querySelector('[data-src]');
  const STORY = '.cs-chapter:not([data-ch=every-file]):not([data-ch=every-function])';
  const links = () => [...read.querySelectorAll(`${STORY} .cs-link`)];
  const heads = [...read.querySelectorAll('.cs-h')];
  let current = null; // the code link that's open
  let shownPath = '';

  // "Walk through the code" on every heading whose section has two or more code links.
  read.querySelectorAll('h2.cs-h, h3.cs-h').forEach((h) => {
    const level = Number(h.tagName[1]);
    let n = 0;
    for (let el = h.nextElementSibling; el && !(el.matches('.cs-h') && Number(el.tagName[1]) <= level); el = el.nextElementSibling) n += el.querySelectorAll('.cs-link').length;
    if (n >= 2 && h.closest(STORY)) h.insertAdjacentHTML('beforeend', String(html` <button class="cs-walk" data-walk>${raw(icon('footprints', 13))}Walk through its code (${n})</button>`));
  });

  /** Open the code side at `ref` ('path:from-to'), lighting up those lines and showing that function's own explanation. */
  async function showCode(ref, link) {
    const m = /^(.+):(\d+)-(\d+)$/.exec(ref || '');
    if (!m) return;
    const [, path, a, b] = m;
    const start = Number(a);
    const end = Number(b);
    read.querySelectorAll('.cs-link.on').forEach((x) => x.classList.remove('on'));
    current = link || null;
    link?.classList.add('on');
    if (body.dataset.codeOpen !== 'true') {
      keepInPlace(link || topHeading());
      body.dataset.codeOpen = 'true';
      page.classList.add('code-open');
    }
    const sym = sheet.index.find((s) => s.path === path && s.start === start);
    const name = link?.dataset.name || sym?.name || '';
    mount(page.querySelector('[data-where]'), html`<span class="cs-mono">${path}</span>${name ? html`<b>› ${name}</b>` : ''}<span class="cs-lines">${start ? `lines ${start}–${end}` : 'whole file'}</span>`);
    page.querySelector('[data-gh]').href = github(sheet, path, start, end);
    const doc = sym?.doc || (!start ? sheet.summaries[path] : '');
    mount(page.querySelector('[data-doc]'), doc ? html`${raw(icon('sparkles', 14))}<span>${sym?.route ? html`<code>${sym.route}</code> ` : ''}${doc}</span>` : '');
    page.querySelector('[data-doc]').hidden = !doc;
    stepLabel();
    if (shownPath !== path) {
      mount(src, html`<div class="cs-src-wait">Loading ${path}…</div>`);
      let text;
      try { text = await fileText(path); } catch (err) {
        mount(src, html`<div class="cs-src-wait">${raw(icon('triangle-alert', 18))}<div>This file isn't on this server (${err.message}).<br>
          <a href="${github(sheet, path, start, end)}" target="_blank" rel="noopener noreferrer">Open it on GitHub</a></div></div>`);
        shownPath = '';
        return;
      }
      if (current !== (link || null)) return; // another link was clicked while this loaded
      mount(src, html`<ol class="cs-lines-list">${colour(text, path).map((l, i) => html`<li data-n="${i + 1}"><span class="cs-n">${i + 1}</span><span class="cs-t">${l}</span></li>`)}</ol>`);
      shownPath = path;
    }
    src.querySelectorAll('li.hit').forEach((li) => li.classList.remove('hit', 'hit-first', 'hit-last'));
    if (start) {
      for (let n = start; n <= end; n++) src.querySelector(`li[data-n="${n}"]`)?.classList.add('hit');
      src.querySelector(`li[data-n="${start}"]`)?.classList.add('hit-first');
      src.querySelector(`li[data-n="${end}"]`)?.classList.add('hit-last');
      const first = src.querySelector(`li[data-n="${start}"]`);
      const y = !first ? 0 : src.scrollTop + first.getBoundingClientRect().top - src.getBoundingClientRect().top - 48;
      if (first) src.scrollTo({ top: Math.max(0, y), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    } else {
      src.scrollTo({ top: 0 });
    }
    setQuery({ code: ref });
  }

  /** "3 of 41 · Submittals" under the arrows: where the open link sits among all code links, and its section. */
  function stepLabel() {
    const all = links();
    const i = current ? all.indexOf(current) : -1;
    const sec = current ? sectionOf(current) : null;
    const stepEl = page.querySelector('[data-step]');
    mount(stepEl, i >= 0 ? html`${i + 1} / ${all.length}` : '');
    stepEl.title = i >= 0 ? `Code link ${i + 1} of ${all.length}${sec ? ` · ${sec}` : ''}` : '';
    page.querySelector('[data-act=prev]').disabled = i <= 0;
    page.querySelector('[data-act=next]').disabled = i < 0 || i >= all.length - 1;
  }

  /** The title of the heading a link sits under. */
  function sectionOf(el) {
    let n = el.closest('p, li, div, table, section');
    while (n && n !== read) {
      for (let s = n; s; s = s.previousElementSibling) if (s.matches?.('.cs-h')) return s.textContent.replace(/Walk through.*$/, '').trim();
      n = n.parentElement;
    }
    return '';
  }

  /** Open the next (+1) or previous (-1) code link, keeping it in view on the reading side. */
  function step(dir) {
    const all = links();
    const i = current ? all.indexOf(current) : -1;
    const next = all[Math.min(all.length - 1, Math.max(0, i + dir))];
    if (!next || next === current) return;
    next.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    showCode(next.dataset.code, next);
  }

  /** While the code side slides open or shut the text re-flows; keep `el` at the same height on screen so you don't lose your place. */
  function keepInPlace(el) {
    if (!el) return;
    const at = el.getBoundingClientRect().top;
    const until = performance.now() + 450;
    const hold = () => {
      read.scrollTop += el.getBoundingClientRect().top - at;
      if (performance.now() < until) requestAnimationFrame(hold);
    };
    requestAnimationFrame(hold);
  }

  /** The heading at the top of the reading side right now. */
  function topHeading() {
    const top = read.getBoundingClientRect().top;
    return heads.filter((h) => h.getBoundingClientRect().top - top <= 90).pop() || heads[0];
  }

  /** Close the code side and un-highlight the open link. */
  function closeCode() {
    keepInPlace(current || topHeading());
    body.dataset.codeOpen = 'false';
    page.classList.remove('code-open');
    read.querySelectorAll('.cs-link.on').forEach((x) => x.classList.remove('on'));
    current = null;
    setQuery({ code: null });
  }

  /** Scroll the reading side to a heading by its anchor. */
  function goTo(anchor, smooth = true) {
    const h = read.querySelector(`#cs-${CSS.escape(encodeURIComponent(anchor))}`);
    if (!h) return false;
    h.scrollIntoView({ block: 'start', behavior: smooth && !matchMedia('(prefers-reduced-motion: reduce)').matches ? 'smooth' : 'instant' });
    page.classList.remove('toc-open');
    return true;
  }

  // Contents follows your reading: the chapter on screen is highlighted (and remembered in the address).
  let lastAt = '';
  const spy = new IntersectionObserver(() => {
    const top = read.getBoundingClientRect().top;
    let at = heads[0];
    for (const h of heads) { if (h.getBoundingClientRect().top - top <= 90) at = h; else break; }
    if (!at || at.dataset.anchor === lastAt) return;
    lastAt = at.dataset.anchor;
    const ch = at.closest('.cs-chapter')?.dataset.ch;
    page.querySelectorAll('.cs-toc .on').forEach((x) => x.classList.remove('on'));
    page.querySelector(`.cs-toc-ch[data-ch="${CSS.escape(ch || '')}"]`)?.classList.add('on');
    page.querySelector(`.cs-toc a[data-go="${CSS.escape(decodeURIComponent(lastAt))}"]`)?.classList.add('on');
    setQuery({ at: decodeURIComponent(lastAt), tool: null });
  }, { root: read, rootMargin: '0px 0px -70% 0px', threshold: [0, 1] });
  heads.forEach((h) => spy.observe(h));

  // Search: chapters, headings and every function.
  const box = page.querySelector('[data-search]');
  const results = page.querySelector('[data-results]');
  const headings = sheet.chapters.flatMap((c) => [{ anchor: c.id, title: c.title, chapter: '' }, ...c.sections.map((s) => ({ anchor: s.anchor, title: s.title, chapter: c.title }))]);
  box.addEventListener('input', () => {
    const t = box.value.trim().toLowerCase();
    if (t.length < 2) { results.hidden = true; return; }
    const hs = headings.filter((h) => h.title.toLowerCase().includes(t)).slice(0, 6);
    const fs = sheet.index.filter((s) => s.kind !== 'constant' && (s.name.toLowerCase().includes(t) || s.doc.toLowerCase().includes(t))).slice(0, 8);
    mount(results, html`${hs.map((h) => html`<button class="cs-r" data-go="${h.anchor}">${raw(icon('book-open', 14))}<span><b>${h.title}</b>${h.chapter ? html`<small>${h.chapter}</small>` : ''}</span></button>`)}
      ${fs.map((s) => html`<button class="cs-r" data-code="${s.path}:${s.start}-${s.end}" data-name="${s.name}">${raw(icon('code-xml', 14))}<span><b class="cs-mono">${s.name}</b><small>${s.doc || s.path}</small></span></button>`)}
      ${hs.length || fs.length ? '' : html`<div class="cs-r small muted">Nothing matches "${box.value}".</div>`}`);
    results.hidden = false;
  });
  box.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') results.querySelector('.cs-r[data-go], .cs-r[data-code]')?.click();
    if (e.key === 'Escape') { results.hidden = true; box.blur(); }
  });

  // Filtering the "Every function" list.
  const fnFilter = read.querySelector('.cs-fn-filter');
  fnFilter?.addEventListener('input', () => {
    const t = fnFilter.value.trim().toLowerCase();
    read.querySelectorAll('.cs-fn').forEach((r) => { r.hidden = Boolean(t) && !r.dataset.text.includes(t); });
    read.querySelectorAll('.cs-fn-file').forEach((s) => { s.hidden = Boolean(t) && !s.dataset.file.toLowerCase().includes(t) && !s.querySelector('.cs-fn:not([hidden])'); });
  });

  page.addEventListener('click', (e) => {
    const code = e.target.closest('[data-code]');
    if (code && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      e.preventDefault();
      results.hidden = true;
      // From search: prefer the place a chapter explains it (and scroll there), else the function list.
      let link = code.classList.contains('cs-link') ? code : null;
      if (!link) {
        link = read.querySelector(`${STORY} .cs-link[data-code="${CSS.escape(code.dataset.code)}"]`);
        link?.scrollIntoView({ block: 'center' });
        link ||= read.querySelector(`.cs-link[data-code="${CSS.escape(code.dataset.code)}"]`);
      }
      showCode(code.dataset.code, link);
      return;
    }
    const go = e.target.closest('[data-go]');
    if (go) { e.preventDefault(); results.hidden = true; box.value = ''; goTo(go.dataset.go); return; }
    const walk = e.target.closest('[data-walk]');
    if (walk) {
      const h = walk.closest('.cs-h');
      let first = null;
      for (let el = h.nextElementSibling; el && !first; el = el.nextElementSibling) first = el.querySelector?.('.cs-link');
      if (first) { first.scrollIntoView({ block: 'center' }); showCode(first.dataset.code, first); }
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'next') step(1);
    else if (act === 'prev') step(-1);
    else if (act === 'close') closeCode();
    else if (act === 'toc') page.classList.toggle('toc-open');
    if (!e.target.closest('.cs-search')) results.hidden = true;
  });

  // Drag the line between the two sides to give the code more or less room (remembered).
  const gutter = page.querySelector('[data-gutter]');
  const setSplit = (pct) => { const v = Math.round(Math.min(70, Math.max(28, pct))); page.style.setProperty('--cs-code-w', `${v}%`); return v; };
  gutter.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    gutter.setPointerCapture(e.pointerId);
    const box2 = body.getBoundingClientRect();
    const move = (ev) => setSplit(((box2.right - ev.clientX) / box2.width) * 100);
    const up = (ev) => { gutter.removeEventListener('pointermove', move); gutter.removeEventListener('pointerup', up); setPref('cheatsheet:split', setSplit(((box2.right - ev.clientX) / box2.width) * 100)); };
    gutter.addEventListener('pointermove', move);
    gutter.addEventListener('pointerup', up);
  });
  gutter.addEventListener('keydown', (e) => {
    const cur = parseFloat(getComputedStyle(page).getPropertyValue('--cs-code-w')) || 46;
    if (e.key === 'ArrowLeft') setPref('cheatsheet:split', setSplit(cur + 4));
    if (e.key === 'ArrowRight') setPref('cheatsheet:split', setSplit(cur - 4));
  });

  // Keys: ] next, [ previous, Esc close (not while typing).
  const onKey = (e) => {
    if (!page.isConnected || e.target.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === ']') { e.preventDefault(); step(1); }
    if (e.key === '[') { e.preventDefault(); step(-1); }
    if (e.key === 'Escape' && body.dataset.codeOpen === 'true' && !document.querySelector('.overlay, .drawer-wrap.open')) closeCode();
  };
  window.addEventListener('keydown', onKey);

  // Where to start: a tool's chapter, a heading, and/or an open code view from the address.
  const chapter = q.tool ? sheet.chapters.find((c) => c.tools.includes(q.tool)) : null;
  if (q.tool && !chapter) toast("That page doesn't have its own chapter yet - here's the contents.", 'info');
  // Land on the tool's own section when its chapter covers several tools (e.g. "Deliveries" inside Field tools).
  const name = (state.toolsById[q.tool]?.name || '').toLowerCase();
  const section = chapter && name ? chapter.sections.find((s) => s.title.toLowerCase().startsWith(name)) : null;
  requestAnimationFrame(() => {
    if (chapter) goTo((section || chapter).anchor || chapter.id, false);
    else if (q.at) goTo(q.at, false);
    if (q.code) {
      const link = read.querySelector(`.cs-link[data-code="${CSS.escape(q.code)}"]`);
      showCode(q.code, link);
    }
  });

  return () => { window.removeEventListener('keydown', onKey); spy.disconnect(); };
}
