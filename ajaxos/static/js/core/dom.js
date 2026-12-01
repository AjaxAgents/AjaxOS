// ============================================================================
// DOM helpers: build HTML safely, find elements, format numbers and dates.
//
// ELI5: `html` is how every page writes its HTML. Anything you drop into it with
// ${...} is automatically made safe ("escaped"), so text from a database - say an
// RFI subject containing "<script>" - shows up as plain text and can never run.
// To insert HTML you built yourself (like an icon), wrap it in raw(...).
// ============================================================================

class Safe {
  constructor(s) { this.s = s; }
  toString() { return this.s; }
}

const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

/** Mark a string as already-safe HTML (only for HTML we wrote ourselves). */
export const raw = (s) => new Safe(String(s ?? ''));

function part(v) {
  if (v instanceof Safe) return v.s;
  if (Array.isArray(v)) return v.map(part).join('');
  if (v === null || v === undefined || v === false) return '';
  return esc(v);
}

/** Tagged template: html`<b>${name}</b>` -> safe HTML. */
export function html(strings, ...vals) {
  let out = strings[0];
  for (let i = 0; i < vals.length; i++) out += part(vals[i]) + strings[i + 1];
  return new Safe(out);
}

/** Replace an element's contents with safe HTML. */
export function mount(el, content) { el.innerHTML = String(content); return el; }

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

/** Build one element from an HTML string. */
export function el(content) {
  const t = document.createElement('template');
  t.innerHTML = String(content).trim();
  return t.content.firstElementChild;
}

/** Event delegation: run `fn` when an element matching `selector` inside `root` gets `type`. */
export function on(root, type, selector, fn) {
  const handler = (e) => {
    const target = e.target.closest(selector);
    if (target && root.contains(target)) fn(e, target);
  };
  root.addEventListener(type, handler);
  return () => root.removeEventListener(type, handler);
}

export const debounce = (fn, ms = 250) => {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
};

// ----------------------------------------------------------------------------
// Formatting. Money arrives from the server in whole CENTS.
// ----------------------------------------------------------------------------

const usd0 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const usd2 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2 });
const n0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });

/** $1,234,567 (whole dollars) from cents. */
export const money = (cents) => (cents === null || cents === undefined ? '—' : usd0.format(cents / 100));
/** $1,234,567.89 from cents. */
export const money2 = (cents) => (cents === null || cents === undefined ? '—' : usd2.format(cents / 100));
/** $48.6M / $512K - short form for big numbers on cards. */
export function moneyShort(cents) {
  if (cents === null || cents === undefined) return '—';
  const d = cents / 100, a = Math.abs(d), s = d < 0 ? '-' : '';
  if (a >= 1e9) return `${s}$${(a / 1e9).toFixed(2)}B`;
  if (a >= 1e6) return `${s}$${(a / 1e6).toFixed(a >= 1e8 ? 0 : 1)}M`;
  if (a >= 1e3) return `${s}$${(a / 1e3).toFixed(0)}K`;
  return `${s}$${a.toFixed(0)}`;
}
export const num = (v) => (v === null || v === undefined ? '—' : n0.format(v));
export const pct = (v, digits = 0) => (v === null || v === undefined ? '—' : `${Number(v).toFixed(digits)}%`);
export const signed = (v) => (v === null || v === undefined ? '—' : `${v > 0 ? '+' : ''}${v}`);

/** Parse 'YYYY-MM-DD' as a LOCAL date (new Date('2026-12-01') would be UTC midnight - the day before in Florida). */
export function parseDate(s) {
  if (!s) return null;
  if (s instanceof Date) return s;
  const [y, m, d] = String(s).slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, d);
}
export const iso = (d) => {
  const x = parseDate(d);
  return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`;
};
export const todayIso = () => iso(new Date());
export const addDays = (d, n) => { const x = new Date(parseDate(d)); x.setDate(x.getDate() + n); return x; };
export const daysBetween = (a, b) => Math.round((parseDate(b) - parseDate(a)) / 86400000);

const fmtShort = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });
const fmtLong = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
const fmtDow = new Intl.DateTimeFormat('en-US', { weekday: 'short' });
const fmtFull = new Intl.DateTimeFormat('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
const fmtMonth = new Intl.DateTimeFormat('en-US', { month: 'short', year: '2-digit' });

/** "Dec 1" (adds the year when it isn't this year). */
export function date(s) {
  const d = parseDate(s);
  if (!d) return '—';
  return d.getFullYear() === new Date().getFullYear() ? fmtShort.format(d) : fmtLong.format(d);
}
/** "06-May-27" - the compact style schedulers know from P6, used in dense grids. */
export function dateP6(s) {
  const d = parseDate(s);
  if (!d) return '';
  return `${String(d.getDate()).padStart(2, '0')}-${d.toLocaleString('en-US', { month: 'short' })}-${String(d.getFullYear()).slice(2)}`;
}
export const dateLong = (s) => (s ? fmtLong.format(parseDate(s)) : '—');
export const dateFull = (s) => (s ? fmtFull.format(parseDate(s)) : '—');
export const dow = (s) => fmtDow.format(parseDate(s));
export const monthLabel = (s) => fmtMonth.format(parseDate(s));
export function timeAgo(ts) {
  const diff = (Date.now() - new Date(ts).getTime()) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)} min ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} h ago`;
  return date(new Date(ts));
}
/** "in 3 days" / "2 days ago" / "today" relative to today. */
export function relDays(s) {
  const n = daysBetween(todayIso(), s);
  if (n === 0) return 'today';
  if (n === 1) return 'tomorrow';
  if (n === -1) return 'yesterday';
  return n > 0 ? `in ${n} days` : `${-n} days ago`;
}
