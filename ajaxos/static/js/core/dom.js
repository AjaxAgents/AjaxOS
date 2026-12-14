// ============================================================================
// DOM helpers: build HTML safely, find elements, format numbers and dates.
//
// ELI5: `html` is how every page writes its HTML. Anything you drop into it with
// ${...} is automatically made safe ("escaped"), so text from a database - say an
// RFI subject containing "<script>" - shows up as plain text and can never run.
// To insert HTML you built yourself (like an icon), wrap it in raw(...).
// ============================================================================

/** A wrapper meaning 'this HTML is already safe, don't escape it again' (made only by raw() and html``). */
class Safe {
  /** Hold the safe HTML text. */
  constructor(s) { this.s = s; }
  /** Give back the HTML text when the page needs it. */
  toString() { return this.s; }
}

const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
/** Make text harmless inside HTML: & < > " ' become their HTML codes, so typed text can never become code. */
export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

/** Mark a string as already-safe HTML (only for HTML we wrote ourselves). */
export const raw = (s) => new Safe(String(s ?? ''));

/** How html`` treats each ${value}: safe HTML as is, lists joined, nothing for null/false, and everything else escaped. */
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

/** Find the first element matching a CSS selector (shorthand for querySelector). */
export const $ = (sel, root = document) => root.querySelector(sel);
/** Find every element matching a CSS selector, as a list. */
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

/** Wait until calls stop for a moment before running fn - e.g. search only after you pause typing. */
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
/** A whole number with thousands separators ('—' when there's no value). */
export const num = (v) => (v === null || v === undefined ? '—' : n0.format(v));
/** A percentage with the given decimals ('—' when there's no value). */
export const pct = (v, digits = 0) => (v === null || v === undefined ? '—' : `${Number(v).toFixed(digits)}%`);
/** A number with a + in front when it's positive (for changes). */
export const signed = (v) => (v === null || v === undefined ? '—' : `${v > 0 ? '+' : ''}${v}`);

/** Parse 'YYYY-MM-DD' as a LOCAL date (new Date('2026-12-01') would be UTC midnight - the day before in Florida). */
export function parseDate(s) {
  if (!s) return null;
  if (s instanceof Date) return s;
  const [y, m, d] = String(s).slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, d);
}
/** A date as 'YYYY-MM-DD'. */
export const iso = (d) => {
  const x = parseDate(d);
  return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`;
};
/** Today's date as 'YYYY-MM-DD' (in your own time zone). */
export const todayIso = () => iso(new Date());
/** A date n calendar days later (or earlier, for negative n). */
export const addDays = (d, n) => { const x = new Date(parseDate(d)); x.setDate(x.getDate() + n); return x; };
/** How many calendar days from date a to date b. */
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
/** 'Nov 30, 2026' ('—' when there's no date). */
export const dateLong = (s) => (s ? fmtLong.format(parseDate(s)) : '—');
/** 'Monday, November 30, 2026'. */
export const dateFull = (s) => (s ? fmtFull.format(parseDate(s)) : '—');
/** The day of the week, short ('Mon'). */
export const dow = (s) => fmtDow.format(parseDate(s));
/** 'November 2026'. */
export const monthLabel = (s) => fmtMonth.format(parseDate(s));
/** 'just now', '5 min ago', '3 h ago', or the date for anything older than a day. */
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
