// ============================================================================
// Financials (from CMiC): Budget, Change Orders, and Billing & Cash.
//
// ELI5:
//  - Budget: every cost code - what we planned to spend, what we've committed
//    in subcontracts, what we've spent, and what we now expect to spend in total.
//    Red means the forecast is over budget.
//  - Change Orders: changes to the owner's contract (money and days).
//  - Billing & Cash: month by month, have we billed the owner for what we've
//    spent? Click any month to see the BGI formulas worked out with real numbers.
// ============================================================================

import { api } from '../core/api.js';
import { date, dateLong, html, money, money2, moneyShort, monthLabel, mount, pct, raw } from '../core/dom.js';
import { pageHead, statusPill } from '../shell/page.js';
import { lineChart } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { openDrawer } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

/** Add up one column across rows. */
const sum = (rows, k) => rows.reduce((t, r) => t + (r[k] || 0), 0);

// ---------------------------------------------------------------------------- budget
export async function renderBudget(ctx) {
  const pid = ctx.project.id;
  const data = await api.get(`/api/projects/${pid}/budget`);
  if (!ctx.isCurrent()) return;
  const s = data.summary;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`<button class="btn" data-uc="Budget export to Excel">${raw(icon('download', 16))}Export</button><button class="btn" data-uc="Budget forecast editing" data-uc-note="Update forecast-to-complete by cost code and push it back to CMiC.">${raw(icon('pencil', 16))}Edit forecast</button>` })}
    <div class="panel kpi-strip" style="margin-bottom:14px">
      <div class="kpi"><span class="kpi-label">Revised budget</span><span class="kpi-value">${moneyShort(s.revised_budget)}</span><span class="kpi-sub">original ${moneyShort(s.original_budget)}</span></div>
      <div class="kpi"><span class="kpi-label">Committed</span><span class="kpi-value">${moneyShort(s.committed)}</span><span class="kpi-sub">${pct((s.committed / s.revised_budget) * 100)} of budget bought out</span></div>
      <div class="kpi"><span class="kpi-label">Cost to date</span><span class="kpi-value">${moneyShort(s.cost_to_date)}</span><span class="kpi-sub">${pct((s.cost_to_date / s.projected_cost) * 100)} of forecast</span></div>
      <div class="kpi"><span class="kpi-label">Forecast at completion</span><span class="kpi-value">${moneyShort(s.projected_cost)}</span><span class="kpi-sub">all cost codes</span></div>
      <div class="kpi"><span class="kpi-label">Variance</span><span class="kpi-value ${s.projected_variance < 0 ? 't-crit' : 't-ok'}">${moneyShort(s.projected_variance)}</span><span class="kpi-sub">${s.projected_variance < 0 ? 'forecast over budget' : 'forecast under budget'}</span></div>
      <div class="kpi"><span class="kpi-label">Pending changes</span><span class="kpi-value">${moneyShort(s.co_pending)}</span><span class="kpi-sub">${s.co_pending_count} change orders</span></div>
    </div>
    <div data-slot="table"></div></div>`);
  new DataTable(ctx.main.querySelector('[data-slot=table]'), {
    id: 'budget', rows: data.lines, searchPlaceholder: 'Search cost codes', sort: { key: 'cost_code', dir: 'asc' },
    columns: [
      { key: 'cost_code', label: 'Cost code', render: (b) => html`<span class="strong">${b.cost_code}</span>` },
      { key: 'description', label: 'Description' },
      { key: 'category', label: 'Category', filter: true, group: true },
      { key: 'original_cents', label: 'Original', num: true, render: (b) => money(b.original_cents) },
      { key: 'approved_changes_cents', label: 'Changes', num: true, render: (b) => money(b.approved_changes_cents) },
      { key: 'revised_cents', label: 'Revised budget', num: true, render: (b) => money(b.revised_cents) },
      { key: 'committed_cents', label: 'Committed', num: true, render: (b) => money(b.committed_cents) },
      { key: 'cost_to_date_cents', label: 'Cost to date', num: true, render: (b) => money(b.cost_to_date_cents) },
      { key: 'pct_spent', label: '% spent', num: true, render: (b) => html`<div class="row" style="justify-content:flex-end;gap:8px"><div class="bar" style="width:60px"><span style="width:${Math.min(b.pct_spent, 100)}%"></span></div>${pct(b.pct_spent)}</div>` },
      { key: 'projected_cents', label: 'Forecast', num: true, render: (b) => money(b.projected_cents) },
      { key: 'variance_cents', label: 'Variance', num: true, render: (b) => html`<span class="${b.variance_cents < 0 ? 't-crit strong' : ''}">${money(b.variance_cents)}</span>` },
      { key: 'uncommitted_cents', label: 'Uncommitted', num: true, hidden: true, render: (b) => money(b.uncommitted_cents) },
    ],
    footer: (rows) => ({
      cost_code: 'Total', original_cents: money(sum(rows, 'original_cents')), approved_changes_cents: money(sum(rows, 'approved_changes_cents')),
      revised_cents: money(sum(rows, 'revised_cents')), committed_cents: money(sum(rows, 'committed_cents')), cost_to_date_cents: money(sum(rows, 'cost_to_date_cents')),
      projected_cents: money(sum(rows, 'projected_cents')), variance_cents: html`<span class="${sum(rows, 'variance_cents') < 0 ? 't-crit' : ''}">${money(sum(rows, 'variance_cents'))}</span>`,
      uncommitted_cents: money(sum(rows, 'uncommitted_cents')),
    }),
    footNote: 'Source: CMiC job cost (demo data)',
  });
}

// ---------------------------------------------------------------------------- change orders
export async function renderChangeOrders(ctx) {
  const pid = ctx.project.id;
  const rows = await api.get(`/api/projects/${pid}/change-orders`);
  if (!ctx.isCurrent()) return;
  const by = (st) => rows.filter((r) => r.status === st);
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`<button class="btn" data-uc="Change event workflow" data-uc-note="Track potential changes from RFI or field issue, to pricing, to owner approval.">${raw(icon('plus', 16))}New change event</button>` })}
    <div class="panel kpi-strip" style="margin-bottom:14px">
      <div class="kpi"><span class="kpi-label">Approved</span><span class="kpi-value">${moneyShort(sum(by('Approved'), 'amount_cents'))}</span><span class="kpi-sub">${by('Approved').length} change orders, ${sum(by('Approved'), 'schedule_days')} days</span></div>
      <div class="kpi"><span class="kpi-label">Pending</span><span class="kpi-value">${moneyShort(sum(by('Pending'), 'amount_cents'))}</span><span class="kpi-sub">${by('Pending').length} waiting on the owner</span></div>
      <div class="kpi"><span class="kpi-label">Rejected</span><span class="kpi-value">${moneyShort(sum(by('Rejected'), 'amount_cents'))}</span><span class="kpi-sub">${by('Rejected').length} change orders</span></div>
      <div class="kpi"><span class="kpi-label">Contract value now</span><span class="kpi-value">${moneyShort(ctx.project.contract_value_cents)}</span><span class="kpi-sub">including approved changes</span></div>
    </div><div data-slot="table"></div></div>`);
  new DataTable(ctx.main.querySelector('[data-slot=table]'), {
    id: 'change_orders', rows, sort: { key: 'number', dir: 'asc' },
    columns: [
      { key: 'number', label: 'Number', render: (c) => html`<span class="strong">${c.number}</span>` },
      { key: 'title', label: 'Title' },
      { key: 'reason', label: 'Reason', filter: true, group: true },
      { key: 'status', label: 'Status', filter: true, group: true, render: (c) => statusPill(c.status) },
      { key: 'amount_cents', label: 'Amount', num: true, render: (c) => html`<span class="${c.amount_cents < 0 ? 't-ok' : ''}">${money(c.amount_cents)}</span>` },
      { key: 'schedule_days', label: 'Days', num: true },
      { key: 'created', label: 'Created', render: (c) => date(c.created) },
      { key: 'approved', label: 'Approved', render: (c) => date(c.approved) },
    ],
    footer: (r) => ({ number: 'Total', amount_cents: money(sum(r, 'amount_cents')), schedule_days: sum(r, 'schedule_days') }),
    footNote: 'Source: CMiC (demo data)',
  });
}

// ---------------------------------------------------------------------------- billing & cash
export async function renderBilling(ctx) {
  const pid = ctx.project.id;
  const { periods } = await api.get(`/api/projects/${pid}/billing`);
  if (!ctx.isCurrent()) return;
  const last = periods.at(-1);
  const f = last?.figures;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { sub: last ? html`Latest month-end: ${dateLong(last.period_end)}. Formulas follow the BGI underbilling rules (E1–E7).` : '' })}
    ${last ? html`<div class="panel kpi-strip" style="margin-bottom:14px">
      <div class="kpi"><span class="kpi-label">Cost to date</span><span class="kpi-value">${moneyShort(last.cost_to_date_cents)}</span><span class="kpi-sub">earned so far</span></div>
      <div class="kpi"><span class="kpi-label">Billed to date</span><span class="kpi-value">${moneyShort(last.billed_to_date_cents)}</span><span class="kpi-sub">${pct((last.billed_to_date_cents / last.contract_value_cents) * 100)} of contract</span></div>
      <div class="kpi"><span class="kpi-label">${f.E1.value >= 0 ? 'Underbilled' : 'Overbilled'} (E1)</span><span class="kpi-value ${f.E1.value > 0 ? 't-warn' : ''}">${moneyShort(Math.abs(f.E1.value))}</span><span class="kpi-sub">cost minus billed</span></div>
      <div class="kpi"><span class="kpi-label">Cash position (E3)</span><span class="kpi-value ${f.E3.value < 0 ? 't-crit' : 't-ok'}">${moneyShort(f.E3.value)}</span><span class="kpi-sub">AR paid minus AP paid</span></div>
      <div class="kpi"><span class="kpi-label">Cash position % (E7)</span><span class="kpi-value">${f.E7.value === null ? '—' : pct(f.E7.value, 1)}</span><span class="kpi-sub">of contract value</span></div>
    </div>` : ''}
    <div class="grid" style="grid-template-columns:minmax(0,1fr)">
      <section class="panel"><div class="panel-head">${raw(icon('chart-line', 17))}<h3>Earned vs billed</h3><span class="muted small right">Monthly, cumulative</span></div><div class="panel-body"><div data-chart></div></div></section>
      <div data-slot="table"></div>
    </div></div>`);
  if (periods.length) {
    lineChart(ctx.main.querySelector('[data-chart]'), {
      labels: periods.map((p) => monthLabel(p.period_end)),
      series: [
        { name: 'Planned cost', color: 'var(--series-ref)', dashed: true, values: periods.map((p) => p.planned_cost_to_date_cents / 100) },
        { name: 'Cost to date', color: 'var(--series-1)', values: periods.map((p) => p.cost_to_date_cents / 100) },
        { name: 'Billed to date', color: 'var(--series-2)', values: periods.map((p) => p.billed_to_date_cents / 100) },
      ], format: (v) => moneyShort(v * 100), height: 260,
    });
  }
  const rows = periods.map((p) => ({ ...p, id: p.period_end, e1: p.figures.E1.value, e3: p.figures.E3.value, e7: p.figures.E7.value })).reverse();
  new DataTable(ctx.main.querySelector('[data-slot=table]'), {
    id: 'billing', rows, search: false,
    columns: [
      { key: 'period_end', label: 'Month-end', render: (p) => html`<span class="link-cell">${dateLong(p.period_end)}</span>` },
      { key: 'contract_value_cents', label: 'Contract', num: true, render: (p) => money(p.contract_value_cents) },
      { key: 'cost_to_date_cents', label: 'Cost to date', num: true, render: (p) => money(p.cost_to_date_cents) },
      { key: 'billed_to_date_cents', label: 'Billed to date', num: true, render: (p) => money(p.billed_to_date_cents) },
      { key: 'e1', label: 'Underbilled (E1)', num: true, render: (p) => html`<span class="${p.e1 > 0 ? 't-warn strong' : ''}">${money(p.e1)}</span>` },
      { key: 'ar_paid_cents', label: 'AR paid', num: true, render: (p) => money(p.ar_paid_cents) },
      { key: 'ar_outstanding_cents', label: 'AR outstanding', num: true, hidden: true, render: (p) => money(p.ar_outstanding_cents) },
      { key: 'e3', label: 'Cash position (E3)', num: true, render: (p) => html`<span class="${p.e3 < 0 ? 't-crit' : ''}">${money(p.e3)}</span>` },
      { key: 'e7', label: 'Cash %', num: true, render: (p) => (p.e7 === null ? '—' : pct(p.e7, 1)) },
      { key: 'flags', label: 'Checks', value: (p) => p.flags.length, render: (p) => (p.flags.length ? html`<span class="pill pill-crit">${p.flags.map((x) => x.rule).join(', ')}</span>` : html`<span class="pill pill-ok">OK</span>`) },
    ],
    onRowClick: (p) => showFormulas(`Month-end ${dateLong(p.period_end)}`, p.figures, p.flags),
    footNote: 'Click a month to see every formula worked out.',
  });
}

/** The "How it was calculated" panel: each rule with the real numbers filled in. */
export function showFormulas(title, figures, flags = [], extra = '') {
  openDrawer({
    title, sub: html`How each figure was calculated`, wide: true,
    body: html`${extra}<div class="formulas">${Object.values(figures).map((f) => html`<div class="formula">
        <div class="row"><span class="tag tag-ajax">${f.rule}</span><b>${f.label}</b><span class="right strong num">${f.rule === 'E7' ? (f.value === null ? '—' : pct(f.value, 2)) : money2(f.value)}</span></div>
        <div class="small muted" style="margin-top:4px">${f.formula}</div>
        <code>${f.worked}</code></div>`)}</div>
      ${flags.length ? html`<div class="callout crit">${raw(icon('triangle-alert', 18))}<div>${flags.map((x) => html`<div><b>${x.rule}</b> ${x.message}</div>`)}</div></div>`
        : html`<div class="callout ok">${raw(icon('circle-check', 18))}<div>Plausibility rules P1 (cost covers AP paid) and P2 (billed within 105% of contract) both hold.</div></div>`}`,
  });
}
