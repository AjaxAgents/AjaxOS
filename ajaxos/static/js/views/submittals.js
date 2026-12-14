// ============================================================================
// Submittals: the register, tied to the schedule.
//
// ELI5: a submittal is the paperwork (product data, shop drawings, samples) a
// subcontractor sends for the architect's approval before buying or building
// something. Procore tracks WHERE each one is; AjaxOS also knows WHEN it's needed
// - because each submittal is linked to the schedule activity it feeds. So the
// register can warn "approval + 150-day lead time lands 12 days after the rooftop
// units are supposed to be set" long before anyone's standing on a roof waiting.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, date, dateLong, html, mount, parseDate, raw, relDays, todayIso } from '../core/dom.js';
import { setQuery } from '../core/router.js';
import { can, state } from '../core/store.js';
import { pageHead, statusPill, tabs } from '../shell/page.js';
import { formModal } from '../ui/form.js';
import { icon } from '../ui/icons.js';
import { openDrawer, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const STATUSES = ['Draft', 'Open', 'Submitted', 'Revise & Resubmit', 'Approved', 'Approved as Noted', 'Rejected', 'Closed'];
const TYPES = ['Product Data', 'Shop Drawings', 'Samples', 'Calculations', 'Mockups', 'Certificates', 'O&M Manuals', 'Warranty'];
const WITH_SUB = ['Draft', 'Open', 'Revise & Resubmit'];

/**
 * The Submittals page: the register with filters and grouping, a drawer per submittal with its procurement timeline, and
 * new/edit.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  let rows = await api.get(`/api/projects/${pid}/submittals`);
  if (!ctx.isCurrent()) return;
  const write = can('submittals', 'write');
  let tab = ctx.route.query.tab || 'all';

  const tabDefs = () => [
    { id: 'all', label: 'All', count: rows.length, f: () => true },
    { id: 'sub', label: 'With subcontractor', count: rows.filter((r) => WITH_SUB.includes(r.status)).length, f: (r) => WITH_SUB.includes(r.status) },
    { id: 'design', label: 'With design team', count: rows.filter((r) => r.status === 'Submitted').length, f: (r) => r.status === 'Submitted' },
    { id: 'overdue', label: 'Overdue', count: rows.filter((r) => r.overdue).length, f: (r) => r.overdue },
    { id: 'risk', label: 'At risk for install', count: rows.filter((r) => r.at_risk).length, f: (r) => r.at_risk },
    { id: 'done', label: 'Approved & closed', count: rows.filter((r) => ['Approved', 'Approved as Noted', 'Closed'].includes(r.status)).length, f: (r) => ['Approved', 'Approved as Noted', 'Closed'].includes(r.status) },
  ];

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      <button class="btn" data-uc="Ajax Submittal Manager pre-review" data-uc-note="Run the cross-examined spec compliance review (Ajax Submittal Manager) on a submittal package and get Bluebeam-ready markups back - from inside AjaxOS.">${raw(icon('scan-search', 16))}Pre-review</button>
      <button class="btn" data-uc="Export submittal log">${raw(icon('download', 16))}Export</button>
      ${write ? html`<button class="btn btn-primary" data-act="new">${raw(icon('plus', 16))}Create</button>` : ''}` })}
    <div data-slot="tabs"></div>
    <div data-slot="table"></div>
  </div>`);
  const page = ctx.main.querySelector('.page');

  const cols = [
    { key: 'number', label: 'Number', render: (r) => html`<span class="link-cell">${r.number}</span>${r.revision ? html` <span class="tag">Rev ${r.revision}</span>` : ''}` },
    { key: 'spec_section', label: 'Spec section', filter: true, group: true, hidden: true },
    { key: 'title', label: 'Title' },
    { key: 'kind', label: 'Type', filter: true, group: true },
    { key: 'status', label: 'Status', filter: true, group: true, render: (r) => statusPill(r.status) },
    { key: 'ball_in_court', label: 'Ball in court', filter: true },
    { key: 'responsible_company', label: 'Responsible', filter: true, group: true, hidden: true },
    { key: 'submit_by', label: 'Submit by', render: (r) => html`<span class="${r.overdue && WITH_SUB.includes(r.status) ? 't-crit strong' : ''}">${date(r.submit_by)}</span>` },
    { key: 'due_from_design', label: 'Due back', render: (r) => html`<span class="${r.overdue && r.status === 'Submitted' ? 't-crit strong' : ''}">${date(r.due_from_design)}</span>` },
    { key: 'lead_time_days', label: 'Lead time', num: true, render: (r) => (r.lead_time_days ? `${r.lead_time_days} d` : '') },
    { key: 'activity_start', label: 'Needed for', value: (r) => r.activity_start, render: (r) => (r.activity_code ? html`<span title="${r.activity_name}">${r.activity_code}</span> <span class="muted">${date(r.activity_start)}</span>${r.activity_critical ? html` <span class="pill pill-crit plain">CP</span>` : ''}` : html`<span class="muted">Not linked</span>`) },
    { key: 'risk', label: 'Install risk', value: (r) => (r.at_risk ? r.risk.days_short : -999), render: (r) => (r.at_risk ? html`<span class="pill pill-crit">${r.risk.days_short} days late</span>` : r.risk ? html`<span class="pill pill-ok">${-r.risk.days_short} days spare</span>` : '') },
    { key: 'returned', label: 'Returned', hidden: true, render: (r) => date(r.returned) },
  ];
  const table = new DataTable(page.querySelector('[data-slot=table]'), {
    id: 'submittals', columns: cols, rows: [], searchPlaceholder: 'Search number, title, section', group: '',
    onRowClick: (r) => openItem(r.id),
  });
  const drawTabs = () => {
    mount(page.querySelector('[data-slot=tabs]'), tabs(tabDefs(), tab));
    table.setRows(rows.filter(tabDefs().find((t) => t.id === tab).f));
  };
  drawTabs();
  page.querySelector('[data-slot=tabs]').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tab]');
    if (b) { tab = b.dataset.tab; setQuery({ tab }); drawTabs(); }
  });

  const refresh = async () => { rows = await api.get(`/api/projects/${pid}/submittals`); drawTabs(); };

  // ------------------------------------------------------------------ details
  function openItem(id) {
    const s = rows.find((r) => r.id === id);
    if (!s) return;
    setQuery({ open: id });
    table.select(id);
    const dr = openDrawer({
      title: s.title, wide: true,
      sub: html`<span class="tag tag-ajax">${s.number}</span>${statusPill(s.status)}${s.at_risk ? html`<span class="pill pill-crit">Install at risk</span>` : ''}`,
      onClose: () => { setQuery({ open: null }); table.select(null); },
      body: html`
        ${s.at_risk ? html`<div class="callout crit">${raw(icon('triangle-alert', 18))}<div><b>This material will arrive ${s.risk.days_short} days after it's needed.</b>
          <div class="small">Expected on site ${dateLong(s.risk.expected_on_site)} (approval + ${s.lead_time_days}-day lead time). ${s.activity_code} ${s.activity_name} starts ${dateLong(s.risk.need_by)}${s.activity_critical ? ' and is on the critical path' : ''}.</div></div></div>` : ''}
        ${timeline(s)}
        <dl class="facts">
          <dt>Spec section</dt><dd>${s.spec_section}</dd>
          <dt>Type</dt><dd>${s.kind}</dd>
          <dt>Responsible</dt><dd>${s.responsible_company}</dd>
          <dt>Ball in court</dt><dd>${s.ball_in_court || '—'}</dd>
          <dt>Feeds activity</dt><dd>${s.activity_code ? html`<a href="#/p/${pid}/schedule?open=${s.activity_id}">${s.activity_code} ${s.activity_name}</a> <span class="muted">starts ${date(s.activity_start)}</span>` : '—'}</dd>
          <dt>Description</dt><dd>${s.description || '—'}</dd>
        </dl>
        ${write ? html`<form class="panel" data-upd style="padding:14px"><div class="section-title">${raw(icon('pencil', 16))}Update</div>
          <div class="form-grid">
            <div class="field"><label>Status</label><select class="select" name="status">${STATUSES.map((x) => html`<option ${x === s.status ? 'selected' : ''}>${x}</option>`)}</select></div>
            <div class="field"><label>Ball in court</label><input class="input" name="ball_in_court" value="${s.ball_in_court}"></div>
          </div><div class="row" style="margin-top:12px"><span class="small muted grow">Moving to Submitted starts a 14-day design review clock.</span><button class="btn btn-primary">Save</button></div></form>` : ''}
        <div class="row small muted">${raw(icon('plug', 14))}Source: ${s.source === 'procore' ? 'Procore' : 'AjaxOS'}${s.synced_at ? `, synced ${date(s.synced_at)}` : ''}</div>`,
    });
    dr.body.querySelector('[data-upd]')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const f = e.target;
      try {
        await api.patch(`/api/projects/${pid}/submittals/${id}`, { status: f.status.value, ball_in_court: f.ball_in_court.value });
        toast(`${s.number} updated`, 'ok');
        await refresh();
        openItem(id);
      } catch (err) { toast(err.message, 'crit'); }
    });
  }

  // ------------------------------------------------------------------ create
  page.querySelector('[data-act=new]')?.addEventListener('click', async () => {
    let acts = [];
    if (can('schedule')) acts = (await api.get(`/api/projects/${pid}/schedule`)).activities.filter((a) => !a.actual_start && !a.is_milestone);
    const sections = [...new Set(rows.map((r) => r.spec_section))].sort();
    const companies = [...new Set(rows.map((r) => r.responsible_company))].sort();
    formModal({
      title: 'Create submittal', submitLabel: 'Create submittal', wide: true,
      fields: [
        { name: 'spec_section', label: 'Spec section', required: true, list: sections, placeholder: '08 71 00 - Door Hardware' },
        { name: 'title', label: 'Title', required: true },
        { name: 'kind', label: 'Type', type: 'select', options: TYPES.map((t) => [t, t]) },
        { name: 'responsible_company', label: 'Responsible company', list: companies },
        { name: 'activity_id', label: 'Feeds schedule activity', type: 'select', numeric: true, span: 2, options: [['', 'Not linked'], ...acts.map((a) => [a.id, `${a.code} ${a.name} (starts ${date(a.early_start)})`])],
          hint: 'Linking lets AjaxOS warn you when approval plus lead time runs past the install date.' },
        { name: 'lead_time_days', label: 'Lead time (calendar days)', type: 'number', min: 0, value: 30 },
        { name: 'submit_by', label: 'Sub must submit by', type: 'date', value: todayIsoPlus(14) },
        { name: 'description', label: 'Notes', type: 'textarea', span: 2, rows: 3 },
      ],
      onSubmit: async (v) => {
        const created = await api.post(`/api/projects/${pid}/submittals`, v);
        toast(`Submittal ${created.number} created`, 'ok');
        await refresh();
        openItem(created.id);
      },
    });
  });

  if (ctx.route.query.open) openItem(Number(ctx.route.query.open));
  if (ctx.route.query.new && write) page.querySelector('[data-act=new]').click();
}

/** The date n days from today as 'YYYY-MM-DD' (for default dates in the form). */
const todayIsoPlus = (n) => { const d = addDays(todayIso(), n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

/** The procurement timeline: submit -> review -> lead time -> on site, against the date it's needed. */
function timeline(s) {
  const need = s.risk?.need_by || s.activity_start;
  const pts = [
    ['Submit by', s.submit_by], ['Sent to design', s.sent_to_design], ['Due back', s.due_from_design], ['Returned', s.returned],
    ['Approval expected', s.risk && !['Approved', 'Approved as Noted'].includes(s.status) ? s.risk.expected_approval : null],
    ['On site (expected)', s.risk?.expected_on_site], ['Needed on site', need],
  ].filter(([, d]) => d);
  if (pts.length < 2) return '';
  const ds = pts.map(([, d]) => parseDate(d));
  const min = Math.min(...ds), max = Math.max(...ds, parseDate(todayIso()));
  const span = Math.max(max - min, 1);
  const x = (d) => ((parseDate(d) - min) / span) * 100;
  // Lead time starts when the design team approves: the actual return date, or - if it's still out or
  // being resubmitted - the date the server expects approval.
  const approval = s.risk?.expected_approval || s.returned || s.due_from_design;
  return html`<div><div class="section-title">Procurement timeline</div><div class="ptl">
    <div class="ptl-track">
      ${approval && s.risk?.expected_on_site ? html`<span class="ptl-seg lead ${s.at_risk ? 'late' : ''}" style="left:${x(approval)}%;width:${x(s.risk.expected_on_site) - x(approval)}%" title="Lead time ${s.lead_time_days} days"></span>` : ''}
      ${s.sent_to_design && approval ? html`<span class="ptl-seg review" style="left:${x(s.sent_to_design)}%;width:${Math.max(x(approval) - x(s.sent_to_design), 0.5)}%" title="Design review"></span>` : ''}
      <span class="ptl-today" style="left:${x(todayIso())}%" title="Today"></span>
      ${need ? html`<span class="ptl-need" style="left:${x(need)}%" title="Needed ${date(need)}"></span>` : ''}
    </div>
    <div class="ptl-points">${pts.map(([l, d]) => html`<div><small>${l}</small><b>${date(d)}</b><span class="muted small">${relDays(d)}</span></div>`)}</div>
    <div class="row small muted" style="gap:14px;margin-top:6px"><span class="row" style="gap:5px"><i class="ptl-key review"></i>Design review</span><span class="row" style="gap:5px"><i class="ptl-key lead"></i>Lead time</span>
      <span class="row" style="gap:5px"><i class="ptl-key need"></i>Needed on site</span><span class="row" style="gap:5px"><i class="ptl-key today"></i>Today</span></div>
  </div></div>`;
}
