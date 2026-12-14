// ============================================================================
// Portfolio (company home): every project's health on one screen.
//
// ELI5: the executive view. Totals across the company along the top, then one
// card per job showing how far along it is (vs. where the plan says it should be),
// whether it will finish on time, and whether it's heading over budget. Switch to
// a table to sort and filter. Click any job to open it.
// ============================================================================

import { date, html, mount, money, moneyShort, pct, raw } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { can, getPref, refreshProjects, setPref, state } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { healthDot } from '../shell/shell.js';
import { icon } from '../ui/icons.js';
import { DataTable } from '../ui/table.js';

const TONE = { 'On track': 'ok', 'At risk': 'warn', Behind: 'crit' };

/**
 * The Portfolio page: every project you can see, as cards or a table, with health, schedule variance and (if you may see
 * money) contract value.
 */
export async function render(ctx) {
  await refreshProjects();
  const ps = state.projects;
  let view = getPref('portfolio:view', 'cards');
  const money_ = can('budget');
  const total = (f) => ps.reduce((a, p) => a + (p[f] || 0), 0);
  const over = ps.reduce((a, p) => a + Math.min(0, p.projected_variance || 0), 0);
  const under = ps.reduce((a, p) => a + Math.max(0, p.underbilled || 0), 0);
  const behind = ps.filter((p) => p.health.status === 'Behind').length;

  const kpis = html`<div class="panel kpi-strip">
    <div class="kpi"><span class="kpi-label">Active projects</span><span class="kpi-value">${ps.length}</span><span class="kpi-sub">${behind} behind schedule</span></div>
    <div class="kpi"><span class="kpi-label">Contract value</span><span class="kpi-value">${moneyShort(total('contract_value_cents'))}</span><span class="kpi-sub">incl. approved changes</span></div>
    ${money_ ? html`
    <div class="kpi"><span class="kpi-label">Cost to date</span><span class="kpi-value">${moneyShort(total('cost_to_date'))}</span><span class="kpi-sub">${pct(total('cost_to_date') / Math.max(total('projected_cost'), 1) * 100)} of forecast cost</span></div>
    <div class="kpi"><span class="kpi-label">Forecast over budget</span><span class="kpi-value ${over < 0 ? 't-crit' : ''}">${moneyShort(-over)}</span><span class="kpi-sub">sum of jobs trending over</span></div>
    <div class="kpi"><span class="kpi-label">Underbilled at month-end</span><span class="kpi-value">${moneyShort(under)}</span><span class="kpi-sub"><a href="#/c/underbilling">Open the schedule</a></span></div>` : ''}
    <div class="kpi"><span class="kpi-label">Open RFIs</span><span class="kpi-value">${total('open_rfis')}</span><span class="kpi-sub">${total('overdue_rfis')} past due</span></div>
  </div>`;

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'Portfolio', crumbs: [['Ajax Building Company', '#/portfolio']], actions: html`
      <div class="btn-group" role="group" aria-label="View">
        <button class="btn" data-view="cards" aria-pressed="${view === 'cards'}">${raw(icon('layout-grid', 16))}Cards</button>
        <button class="btn" data-view="table" aria-pressed="${view === 'table'}">${raw(icon('list-todo', 16))}Table</button></div>
      <button class="btn" data-uc="Portfolio export to Excel">${raw(icon('download', 16))}Export</button>` })}
    ${kpis}
    <div data-slot="body" style="margin-top:16px"></div>
  </div>`);

  const body = ctx.main.querySelector('[data-slot=body]');
  const draw = () => {
    ctx.main.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.view === view));
    if (view === 'table') drawTable(body, ps, money_);
    else mount(body, html`<div class="pcards">${ps.map((p) => card(p, money_))}</div>`);
  };
  ctx.main.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => { view = b.dataset.view; setPref('portfolio:view', view); draw(); }));
  draw();
}

/** One project card: banner, health, % complete, finish-date variance and key counts. */
function card(p, showMoney) {
  const variance = p.variance_days;
  return html`<a class="pcard" href="${projectLink(p.id, 'home')}">
    <div class="pbanner" style="--h:${p.accent_hue}">
      <span class="pnum">${p.number}</span>
      <span class="pstage">${p.stage}</span>
    </div>
    <div class="pcard-body">
      <div class="row" style="align-items:flex-start"><div class="grow"><h3 class="pname">${p.name}</h3>
        <div class="muted small">${p.city}, ${p.state} <span class="sep"></span> ${p.client}</div></div>
        ${statusPill(p.health.status, TONE[p.health.status])}</div>
      <div class="pprog">
        <div class="row small"><span class="strong">${pct(p.pct_complete)} complete</span><span class="muted right">plan says ${pct(p.planned_pct)}</span></div>
        <div class="bar" style="height:8px"><span style="width:${p.pct_complete}%"></span><i style="left:${p.planned_pct}%" title="Planned"></i></div>
      </div>
      <dl class="pfacts">
        <div><dt>Forecast finish</dt><dd>${date(p.forecast_finish)} <span class="${variance > 0 ? 't-crit' : 't-ok'} small">${variance > 0 ? `+${variance}d` : variance < 0 ? `${variance}d` : 'on date'}</span></dd></div>
        ${showMoney ? html`<div><dt>Forecast vs budget</dt><dd class="${p.projected_variance < 0 ? 't-crit' : 't-ok'}">${p.projected_variance < 0 ? '' : '+'}${moneyShort(p.projected_variance)}</dd></div>`
          : html`<div><dt>Contract</dt><dd>${moneyShort(p.contract_value_cents)}</dd></div>`}
        <div><dt>Open RFIs</dt><dd>${p.open_rfis}${p.overdue_rfis ? html` <span class="t-crit small">${p.overdue_rfis} late</span>` : ''}</dd></div>
        <div><dt>Submittals at risk</dt><dd class="${p.submittals_at_risk ? 't-warn' : ''}">${p.submittals_at_risk}</dd></div>
      </dl>
      ${p.health.reasons.length ? html`<div class="preason">${raw(icon('triangle-alert', 14))}<span>${p.health.reasons[0]}</span></div>` : ''}
    </div></a>`;
}

/** The portfolio as a sortable table instead of cards. */
function drawTable(host, ps, showMoney) {
  const cols = [
    { key: 'health', label: '', width: '28px', value: (p) => p.health.status, render: (p) => html`<span class="dot ${healthDot(p)}" title="${p.health.status}"></span>`, filter: true },
    { key: 'number', label: 'Number', render: (p) => html`<span class="link-cell">${p.number}</span>` },
    { key: 'name', label: 'Project' },
    { key: 'city', label: 'Location', value: (p) => `${p.city}, ${p.state}`, filter: true },
    { key: 'sector', label: 'Sector', filter: true, group: true },
    { key: 'stage', label: 'Stage', filter: true, group: true },
    { key: 'pct_complete', label: '% complete', num: true, render: (p) => pct(p.pct_complete) },
    { key: 'variance_days', label: 'Finish variance', num: true, render: (p) => html`<span class="${p.variance_days > 0 ? 't-crit' : ''}">${p.variance_days > 0 ? '+' : ''}${p.variance_days}d</span>` },
    { key: 'forecast_finish', label: 'Forecast finish', render: (p) => date(p.forecast_finish) },
    { key: 'contract_value_cents', label: 'Contract', num: true, render: (p) => money(p.contract_value_cents) },
    ...(showMoney ? [
      { key: 'projected_variance', label: 'Forecast vs budget', num: true, render: (p) => html`<span class="${p.projected_variance < 0 ? 't-crit' : ''}">${money(p.projected_variance)}</span>` },
      { key: 'underbilled', label: 'Underbilled', num: true, render: (p) => money(p.underbilled) },
    ] : []),
    { key: 'open_rfis', label: 'Open RFIs', num: true },
    { key: 'submittals_at_risk', label: 'Submittals at risk', num: true },
    { key: 'project_manager', label: 'PM', hidden: true, filter: true },
    { key: 'superintendent', label: 'Superintendent', hidden: true, filter: true },
  ];
  new DataTable(host, { id: 'portfolio', columns: cols, rows: ps, searchPlaceholder: 'Search projects',
    onRowClick: (p) => { location.hash = projectLink(p.id, 'home'); } });
}
