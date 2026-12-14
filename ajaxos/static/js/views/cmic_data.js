// ============================================================================
// CMiC Data: every CMiC job's month-end figures, sliced any way you like.
//
// ELI5: CMiC's month-end export lists every job in the company. This page puts
// all of it in one table and gives you a dropdown for every way finance and
// operations usually slice it: month-end, business unit, project executive,
// region, area manager, status, billing position, how underbilled, contract
// size, AR status, failed data checks, jobs you follow, jobs linked to AjaxOS -
// plus "group by", column sets and sorting. The numbers at the top add up only
// the rows you're looking at. Click a job for every formula worked out.
// Only people signed in with a company email can open it (registry "cmic" gate).
// Your filters are remembered (preference "cmic-data:view").
// ============================================================================

import { api } from '../core/api.js';
import { dateLong, html, money, mount, pct, raw } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { getPref, setPref } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { downloadFile, toCsv, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';
import { showCmicJob } from './cmic_job.js';

const UNDER_ORDER = ['$1M+', '$100K-$1M', '$10K-$100K', 'Under $10K', 'Even', 'Overbilled'];
const SIZE_ORDER = ['$20M+', '$5M-$20M', '$1M-$5M', 'Under $1M', 'No contract value'];
// Each dropdown: the row field it filters on, its label, and the label for "everything".
const FILTERS = [
  ['bu', 'Business unit', 'All business units'], ['px', 'Project executive', 'All project executives'],
  ['region', 'Region', 'All regions'], ['area_manager', 'Area manager', 'All area managers'],
  ['status', 'Status', 'Started or not'], ['position', 'Billing position', 'Any billing position'],
  ['under_band', 'Underbilled', 'Any amount'], ['size_band', 'Contract size', 'Any contract size'],
  ['ar_status', 'AR status', 'Any AR status'],
];
const GROUPS = [['', 'No grouping'], ['px', 'Project executive'], ['bu', 'Business unit'], ['region', 'Region'], ['area_manager', 'Area manager'],
  ['status', 'Status'], ['under_band', 'Underbilled band'], ['size_band', 'Contract size']];
// Column sets: which columns show. Everything else stays one click away under "Columns".
const COLSETS = {
  billing: ['code', 'name', 'px', 'status', 'contract', 'cost', 'billed', 'under', 'under_change', 'pct_billed', 'failed'],
  cash: ['code', 'name', 'px', 'ar_status', 'billed', 'ar_paid', 'ar_out', 'ap_paid', 'ap_out', 'cash', 'cash_pct'],
  ap: ['code', 'name', 'px', 'ap_paid', 'ap_gc', 'ap_gr', 'ap_trades', 'ap_ins', 'ap_other', 'ap_out', 'ap_open'],
  all: null,
};
const SORTS = [['under:desc', 'Most underbilled first'], ['under_change:desc', 'Biggest increase since last month'], ['contract:desc', 'Largest contract first'],
  ['cash:asc', 'Weakest cash position first'], ['ap_out:desc', 'Most AP outstanding'], ['code:asc', 'Job number']];
/** '1 job' / '3 jobs'. */
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
const DEFAULT_VIEW = { filters: {}, checks: 'all', follow: 'all', linked: 'all', group: '', cols: 'billing', sort: 'under:desc' };

/**
 * The CMiC Data page: load a month-end's jobs, draw the dropdowns, totals strip and table, and wire up the follow stars,
 * export and drawer.
 */
export async function render(ctx) {
  const view = { ...DEFAULT_VIEW, ...getPref('cmic-data:view', {}) };
  const asOf = ctx.route.query.as_of || '';
  const d = await api.get(`/api/cmic/jobs${asOf ? `?as_of=${asOf}` : ''}`);
  if (!ctx.isCurrent()) return;
  if (!d.as_of) {
    mount(ctx.main, html`<div class="page">${pageHead(ctx, { title: 'CMiC Data', crumbs: [['Ajax Building Company', '#/portfolio']] })}
      <section class="panel"><div class="empty">${raw(icon('database', 28))}<b>No CMiC month-end export is loaded yet.</b>
      <div class="small">Finance loads it on the Underbilling page (a file, or straight from BigQuery). Every job appears here as soon as it's in.</div></div></section></div>`);
    return;
  }
  const mine = new Set(d.jobs.filter((j) => j.mine).map((j) => j.code));

  const select = (key, label, options, value, all) => html`<label class="cd-field"><span>${label}</span>
    <select class="select input-sm" data-f="${key}">${all ? html`<option value="">${all}</option>` : ''}${options.map(([v, l]) => html`<option value="${v}" ${String(v) === String(value ?? '') ? 'selected' : ''}>${l}</option>`)}</select></label>`;
  const facetOptions = (f) => {
    let vals = d.facets[f] || [];
    if (f === 'under_band') vals = UNDER_ORDER.filter((v) => vals.includes(v));
    if (f === 'size_band') vals = SIZE_ORDER.filter((v) => vals.includes(v));
    return vals.map((v) => [v, v]);
  };

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, {
      title: 'CMiC Data', crumbs: [['Ajax Building Company', '#/portfolio']],
      sub: 'Every CMiC job, straight from the month-end export. Visible only to people signed in with a company email.',
      actions: html`<button class="btn" data-act="reset">${raw(icon('rotate-ccw', 16))}Reset filters</button>
        <button class="btn" data-act="csv">${raw(icon('download', 16))}Export what's shown</button>`,
    })}
    ${d.source ? html`<div class="ub-source small"><span>${raw(icon('database', 14))} <b>${d.source.filename}</b> <span class="pill ${d.source.source === 'demo' ? 'pill-warn' : 'pill-ok'} plain">${d.source.source === 'demo' ? 'Demo data' : d.source.source === 'bigquery' ? 'BigQuery' : 'File upload'}</span>
      ${d.jobs.length} jobs, month-end ${dateLong(d.as_of)}</span>${d.prior_as_of ? html`<span>${raw(icon('history', 14))} Change compared with ${dateLong(d.prior_as_of)}</span>` : ''}</div>` : ''}
    <section class="panel cd-filters">
      <div class="cd-grid">
        ${select('as_of', 'Month-end', d.months.slice().reverse().map((m) => [m, dateLong(m)]), d.as_of)}
        ${FILTERS.map(([f, label, all]) => select(f, label, facetOptions(f), view.filters[f], all))}
        ${select('checks', 'Data checks', [['all', 'All rows'], ['failing', 'Any check not met'], ['passing', 'Every check met'],
          ...d.facets.failed.map((k) => [k, `${k} not met: ${d.checks[k]}`])], view.checks)}
        ${select('follow', 'Following', [['all', 'All jobs'], ['mine', 'Only my jobs'], ['others', 'Jobs I don\'t follow']], view.follow)}
        ${select('linked', 'In AjaxOS', [['all', 'All jobs'], ['yes', 'Has an AjaxOS project'], ['no', 'CMiC only']], view.linked)}
        ${select('group', 'Group by', GROUPS, view.group)}
        ${select('cols', 'Columns', [['billing', 'Billing'], ['cash', 'Cash, AR and AP'], ['ap', 'AP by category'], ['all', 'Everything']], view.cols)}
        ${select('sort', 'Sort', SORTS, view.sort)}
      </div>
    </section>
    <section class="panel kpi-strip" data-slot="kpis"></section>
    <section class="panel" style="margin-top:14px"><div data-slot="table"></div></section>
  </div>`);
  const page = ctx.main.querySelector('.page');

  const pctCell = (v) => (v === null || v === undefined ? '—' : pct(v * 100, 1));
  const m = (k) => (r) => money(r[k]);
  const table = new DataTable(page.querySelector('[data-slot=table]'), {
    id: 'cmic-data', rowKey: 'code', rows: [], searchPlaceholder: 'Search job number, name, PX…', emptyText: 'No jobs match these filters.',
    onRowClick: (r) => showCmicJob(r.code, d.as_of),
    columns: [
      { key: 'star', label: '', render: (r) => html`<button class="btn btn-ghost btn-icon btn-sm cd-star ${mine.has(r.code) ? 'on' : ''}" data-star="${r.code}" aria-label="${mine.has(r.code) ? 'Stop following' : 'Follow'} ${r.code}" title="${mine.has(r.code) ? 'In My CMiC Jobs' : 'Add to My CMiC Jobs'}">${raw(icon('star', 15))}</button>` },
      { key: 'code', label: 'Job', render: (r) => html`<span class="cd-code"><b>${r.code}</b>${r.project_id ? html` <a class="muted small" href="${projectLink(r.project_id, 'home')}" title="Open in AjaxOS">${raw(icon('external-link', 12))}</a>` : ''}</span>` },
      { key: 'name', label: 'Name' },
      { key: 'px', label: 'Project executive' },
      { key: 'bu', label: 'BU', hidden: true },
      { key: 'region', label: 'Region', hidden: true },
      { key: 'area_manager', label: 'Area manager', hidden: true },
      { key: 'status', label: 'Status' },
      { key: 'start_date', label: 'Start', hidden: true, render: (r) => (r.start_date ? dateLong(r.start_date) : '—') },
      { key: 'ar_status', label: 'AR status', hidden: true },
      { key: 'contract', label: 'Contract', num: true, render: m('contract') },
      { key: 'cost', label: 'Cost to date', num: true, render: m('cost') },
      { key: 'billed', label: 'Billed to date', num: true, render: m('billed') },
      { key: 'under', label: 'Underbilled', num: true, render: (r) => html`<span class="${r.under > 0 ? 'strong' : 't-ok'}">${money(r.under)}</span>` },
      { key: 'under_change', label: 'Change', num: true, render: (r) => (r.under_change === null ? '—' : html`<span class="${r.under_change > 0 ? 't-crit' : r.under_change < 0 ? 't-ok' : ''}">${r.under_change > 0 ? '+' : ''}${money(r.under_change)}</span>`) },
      { key: 'pct_billed', label: 'Billed %', num: true, render: (r) => pctCell(r.pct_billed) },
      { key: 'pct_cost', label: 'Cost %', num: true, hidden: true, render: (r) => pctCell(r.pct_cost) },
      { key: 'ar_paid', label: 'AR paid', num: true, render: m('ar_paid') },
      { key: 'ar_out', label: 'AR outstanding', num: true, render: m('ar_out') },
      { key: 'ap_paid', label: 'AP paid', num: true, render: m('ap_paid') },
      { key: 'ap_gc', label: 'AP GCs', num: true, render: m('ap_gc') },
      { key: 'ap_gr', label: 'AP GRs', num: true, render: m('ap_gr') },
      { key: 'ap_trades', label: 'AP Trades', num: true, render: m('ap_trades') },
      { key: 'ap_ins', label: 'AP Insurance', num: true, render: m('ap_ins') },
      { key: 'ap_other', label: 'AP other', num: true, render: m('ap_other') },
      { key: 'ap_out', label: 'AP outstanding', num: true, render: m('ap_out') },
      { key: 'ap_open', label: 'Open invoices', num: true },
      { key: 'cash', label: 'Cash position', num: true, render: (r) => html`<span class="${r.cash < 0 ? 't-crit' : ''}">${money(r.cash)}</span>` },
      { key: 'cash_pct', label: 'Cash %', num: true, render: (r) => pctCell(r.cash_pct) },
      { key: 'under_band', label: 'Underbilled band', hidden: true },
      { key: 'size_band', label: 'Contract size', hidden: true },
      { key: 'failed', label: 'Checks', value: (r) => r.failed.join(' '), render: (r) => (r.failed.length ? html`<span class="pill pill-warn plain" title="${r.failed.map((k) => `${k}: ${d.checks[k]}`).join('\n')}">${r.failed.join(' ')}</span>` : html`<span class="t-ok small">${raw(icon('circle-check', 13))}</span>`) },
    ],
  });

  /** The rows that pass every dropdown. */
  const shown = () => d.jobs.filter((r) => FILTERS.every(([f]) => !view.filters[f] || r[f] === view.filters[f])
    && (view.checks === 'all' || (view.checks === 'failing' ? r.failed.length > 0 : view.checks === 'passing' ? !r.failed.length : r.failed.includes(view.checks)))
    && (view.follow === 'all' || (view.follow === 'mine') === mine.has(r.code))
    && (view.linked === 'all' || (view.linked === 'yes') === Boolean(r.project_id)));

  /** Redraw the totals strip and the rows for the current dropdowns. */
  function apply() {
    const rows = shown();
    const sum = (k) => rows.reduce((a, r) => a + (r[k] || 0), 0);
    const under = rows.reduce((a, r) => a + Math.max(0, r.under), 0);
    const over = rows.reduce((a, r) => a + Math.min(0, r.under), 0);
    const active = FILTERS.filter(([f]) => view.filters[f]).length + ['checks', 'follow', 'linked'].filter((k) => view[k] !== 'all').length;
    mount(page.querySelector('[data-slot=kpis]'), html`
      <div class="kpi"><span class="kpi-label">Jobs shown</span><span class="kpi-value">${rows.length}</span><span class="kpi-sub">of ${d.jobs.length}${active ? `, ${active} filter${active > 1 ? 's' : ''} on` : ''}</span></div>
      <div class="kpi"><span class="kpi-label">Contract value</span><span class="kpi-value">${money(sum('contract'))}</span><span class="kpi-sub">cost to date ${money(sum('cost'))}</span></div>
      <div class="kpi"><span class="kpi-label">Underbilled</span><span class="kpi-value ${under ? 't-crit' : ''}">${money(under)}</span><span class="kpi-sub">${plural(rows.filter((r) => r.under > 0).length, 'job')} (E1 above zero)</span></div>
      <div class="kpi"><span class="kpi-label">Overbilled</span><span class="kpi-value">${money(-over)}</span><span class="kpi-sub">${plural(rows.filter((r) => r.under < 0).length, 'job')}</span></div>
      <div class="kpi"><span class="kpi-label">Cash position</span><span class="kpi-value ${sum('cash') < 0 ? 't-crit' : ''}">${money(sum('cash'))}</span><span class="kpi-sub">AR paid − AP paid (E3)</span></div>
      <div class="kpi"><span class="kpi-label">AP outstanding</span><span class="kpi-value">${money(sum('ap_out'))}</span><span class="kpi-sub">${sum('ap_open')} open invoices</span></div>`);
    table.setRows(rows);
  }
  /** Columns, sort and grouping come from the dropdowns; header clicks can still re-sort afterwards. */
  function layout() {
    const set = COLSETS[view.cols];
    table.hidden = new Set(set ? table.allCols.filter((c) => !set.includes(c.key) && c.key !== 'star').map((c) => c.key) : []);
    const [key, dir] = view.sort.split(':');
    table.sort = { key, dir };
    table.group = view.group;
    table.save();
    table.renderHead();
  }
  layout();
  apply();

  const save = () => setPref('cmic-data:view', view);
  page.addEventListener('change', (e) => {
    const f = e.target.dataset.f;
    if (!f) return;
    if (f === 'as_of') {
      setQuery({ as_of: e.target.value });
      ctx.route.query.as_of = e.target.value;
      render(ctx);
      return;
    }
    if (FILTERS.some(([k]) => k === f)) view.filters[f] = e.target.value; else view[f] = e.target.value;
    save();
    if (['cols', 'sort', 'group'].includes(f)) layout();
    apply();
  });
  page.addEventListener('click', async (e) => {
    const star = e.target.closest('[data-star]');
    if (star) {
      e.stopPropagation();
      const code = star.dataset.star;
      if (mine.has(code)) mine.delete(code); else mine.add(code);
      try {
        await api.put('/api/cmic/mine', { codes: [...mine] });
        toast(mine.has(code) ? `${code} added to My CMiC Jobs` : `${code} removed from My CMiC Jobs`, 'ok', 1800);
      } catch (err) { toast(err.message, 'crit'); }
      apply();
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'reset') { Object.assign(view, structuredClone(DEFAULT_VIEW)); save(); setQuery({ as_of: null }); ctx.route.query.as_of = ''; render(ctx); }
    if (act === 'csv') {
      const cols = ['code', 'name', 'bu', 'px', 'region', 'area_manager', 'status', 'start_date', 'contract', 'cost', 'billed', 'under', 'under_change',
        'ar_paid', 'ar_out', 'ap_paid', 'ap_gc', 'ap_gr', 'ap_trades', 'ap_ins', 'ap_other', 'ap_out', 'cash', 'cash_pct', 'failed'];
      const moneyCols = new Set(['contract', 'cost', 'billed', 'under', 'under_change', 'ar_paid', 'ar_out', 'ap_paid', 'ap_gc', 'ap_gr', 'ap_trades', 'ap_ins', 'ap_other', 'ap_out', 'cash']);
      const rows = shown().map((r) => cols.map((k) => (moneyCols.has(k) && r[k] !== null ? r[k] / 100 : Array.isArray(r[k]) ? r[k].join(' ') : r[k])));
      downloadFile(`CMiC_jobs_${d.as_of}.csv`, toCsv([cols, ...rows]));
    }
  });
}
