// ============================================================================
// Page building blocks every tool page shares: the header (breadcrumbs, title,
// data-source tag, action buttons), tabs, loading and error states.
//
// ELI5: so every page looks and behaves the same, pages call pageHead({...})
// instead of writing their own header HTML.
//
// Any button with data-uc="Feature name" automatically opens the Under
// Construction popup (wired once in app.js) - the quickest way to add a
// "coming soon" button: <button class="btn" data-uc="Export to Excel">Export</button>
// ============================================================================

import { html, raw } from '../core/dom.js';
import { state, tool } from '../core/store.js';
import { icon } from '../ui/icons.js';
import { noProjectsText, sourceLabel } from './shell.js';

/**
 * ctx: the page context from app.js (has .project and .toolId).
 * opts: { title, actions: safe html, sub: safe html, crumbs: [[label, href]] }
 */
export function pageHead(ctx, { title, actions = '', sub = '', crumbs } = {}) {
  const t = tool(ctx.toolId);
  const p = ctx.project;
  const trail = crumbs || (p ? [[`${p.number} ${p.name}`, `#/p/${p.id}/home`]] : [['Ajax Building Company', '#/portfolio']]);
  const mode = t && state.app.connectors[t.source];
  return html`<div class="page-head">
    <div class="grow" style="min-width:280px">
      <nav class="crumbs" aria-label="Breadcrumb">${trail.map(([label, href], i) => html`${i ? raw(icon('chevron-right', 13)) : ''}<a href="${href}">${label}</a>`)}</nav>
      <div class="page-title"><h1>${title || t?.name || ''}</h1>
        ${t && t.source !== 'ajaxos' && mode !== 'off' ? html`<span class="src" title="Where this tool's data comes from">${sourceLabel(t.source)}${mode === 'demo' ? ' (demo data)' : ''}</span>` : ''}</div>
      ${sub ? html`<div class="muted" style="margin-top:4px">${sub}</div>` : ''}
    </div>
    <div class="page-actions">${actions}${howItWorks(ctx.toolId)}</div>
  </div>`;
}

/** The small book button on every page header that opens this tool's chapter of the CheatSheet. */
function howItWorks(toolId) {
  if (!toolId || toolId === 'cheatsheet' || tool('cheatsheet')?.permission === 'none' || !tool('cheatsheet')) return '';
  return html`<a class="btn btn-ghost btn-icon how-btn" href="#/c/cheatsheet?tool=${toolId}" data-tip="How this page works" aria-label="How this page works">${raw(icon('book-marked', 17))}</a>`;
}

/** Tabs: [{ id, label, count }] -> safe html. The page listens for clicks on [data-tab]. */
export function tabs(list, current) {
  return html`<div class="tabs page-tabs" role="tablist">${list.map((t) => html`<button class="tab" role="tab" data-tab="${t.id}" aria-selected="${t.id === current}">
    ${t.label}${t.count !== undefined ? html`<span class="count">${t.count}</span>` : ''}</button>`)}</div>`;
}

/** A 'Loading...' spinner page while a tool fetches its data. */
export function loading(label = 'Loading') {
  return html`<div class="page"><div class="row" style="padding:40px;justify-content:center;gap:12px;color:var(--muted)"><div class="spinner"></div>${label}…</div></div>`;
}

/** The page for a project tool when there are no projects to open it on (a new live site, or not on a team yet). */
export function noProjects() {
  return html`<div class="page"><div class="panel"><div class="empty">${raw(icon('building-2', 28))}
    <b>No projects yet</b><div>${noProjectsText()}</div></div></div></div>`;
}

/** A friendly 'This page couldn't load' box with the reason and a Reload button. */
export function errorBox(err) {
  return html`<div class="page"><div class="panel"><div class="empty">${raw(icon('triangle-alert', 28))}
    <b>This page couldn't load.</b><div>${err.message || String(err)}</div>
    <a class="btn" href="">Reload</a></div></div></div>`;
}

/** Shown instead of a tool the person's role can't open (a lock, not an error). */
export function noAccess(t, role, backHref) {
  return html`<div class="page"><div class="panel"><div class="empty" style="padding:56px 20px">${raw(icon('lock', 30))}
    <h2>You don't have access to ${t.name}</h2>
    <div style="max-width:460px">${t.gate_blocked
      ? `${t.name} shows CMiC data, which is only for people signed in with an Ajax company email. If you need it for your work, an AjaxOS administrator can grant access on Users & Permissions.`
      : `Your role (${role}) can't open this tool. If you need it for your work, ask an AjaxOS administrator to change your role.`}</div>
    <a class="btn btn-primary" href="${backHref}" style="margin-top:6px">Go back</a></div></div></div>`;
}

/** A pill whose colour follows the meaning of a status word. */
const STATUS_TONE = {
  ok: ['Approved', 'Approved as Noted', 'Closed', 'Passed', 'Arrived', 'On track', 'Live', 'Complete'],
  warn: ['Needs review', 'Revise & Resubmit', 'Partial', 'At risk', 'Requested', 'Pending', 'In progress'],
  crit: ['Rejected', 'Failed', 'No-show', 'Behind', 'Overdue'],
  info: ['Open', 'Scheduled', 'Submitted'],
};
/** A coloured status label: green for done/approved, amber for waiting, red for overdue/rejected (or the tone you pass). */
export function statusPill(status, override) {
  const tone = override || Object.keys(STATUS_TONE).find((k) => STATUS_TONE[k].includes(status)) || '';
  return html`<span class="pill ${tone ? `pill-${tone}` : ''}">${status}</span>`;
}

/** Small "Under construction" button that matches real buttons. */
export function ucButton(label, iconName, what = label) {
  return html`<button class="btn" data-uc="${what}">${iconName ? raw(icon(iconName, 16)) : ''}${label}</button>`;
}
