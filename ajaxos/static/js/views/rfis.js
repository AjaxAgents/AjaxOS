// ============================================================================
// RFIs (Requests For Information): questions to the design team.
//
// ELI5: when the drawings don't answer a question ("which detail applies at grid
// C?"), the field asks the architect in writing. This page lists every RFI, who
// has it (ball in court), how long it's been open, and what it might cost in money
// or days. Because each RFI can point at a schedule activity, AjaxOS warns when an
// unanswered question is sitting on the critical path.
// ============================================================================

import { api } from '../core/api.js';
import { date, dateLong, html, money, mount, raw } from '../core/dom.js';
import { setQuery } from '../core/router.js';
import { can } from '../core/store.js';
import { pageHead, statusPill, tabs } from '../shell/page.js';
import { formModal } from '../ui/form.js';
import { icon } from '../ui/icons.js';
import { openDrawer, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const DESIGN = ['Meridian Architecture Group', 'Atlas Structural Engineers', 'Current MEP Engineering', 'Waypoint Civil'];

/** The RFIs page: the RFI log with filters, a drawer per RFI, and asking or answering an RFI. */
export async function render(ctx) {
  const pid = ctx.project.id;
  let rows = await api.get(`/api/projects/${pid}/rfis`);
  if (!ctx.isCurrent()) return;
  const write = can('rfis', 'write');
  let tab = ctx.route.query.tab || 'open';
  const tabDefs = () => [
    { id: 'open', label: 'Open', count: rows.filter((r) => r.status === 'Open').length, f: (r) => r.status === 'Open' },
    { id: 'overdue', label: 'Overdue', count: rows.filter((r) => r.overdue).length, f: (r) => r.overdue },
    { id: 'critical', label: 'On the critical path', count: rows.filter((r) => r.status === 'Open' && r.activity_critical).length, f: (r) => r.status === 'Open' && r.activity_critical },
    { id: 'closed', label: 'Closed', count: rows.filter((r) => r.status === 'Closed').length, f: (r) => r.status === 'Closed' },
    { id: 'all', label: 'All', count: rows.length, f: () => true },
  ];

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      <button class="btn" data-uc="Export RFI log">${raw(icon('download', 16))}Export</button>
      ${write ? html`<button class="btn btn-primary" data-act="new">${raw(icon('plus', 16))}Create</button>` : ''}` })}
    <div data-slot="tabs"></div><div data-slot="table"></div></div>`);
  const page = ctx.main.querySelector('.page');

  const cols = [
    { key: 'number', label: '#', render: (r) => html`<span class="link-cell">${String(r.number).padStart(3, '0')}</span>`, width: '60px' },
    { key: 'subject', label: 'Subject', render: (r) => html`${r.subject}${r.activity_critical && r.status === 'Open' ? html` <span class="pill pill-crit plain">CP</span>` : ''}` },
    { key: 'status', label: 'Status', filter: true, render: (r) => (r.overdue ? statusPill('Overdue') : statusPill(r.status)) },
    { key: 'ball_in_court', label: 'Ball in court', filter: true, group: true },
    { key: 'created', label: 'Created', render: (r) => date(r.created) },
    { key: 'due', label: 'Due', render: (r) => html`<span class="${r.overdue ? 't-crit strong' : ''}">${date(r.due)}</span>` },
    { key: 'days_open', label: 'Days open', num: true },
    { key: 'cost_impact', label: 'Cost impact', filter: true, render: (r) => (r.cost_impact === 'Yes' ? html`<span class="t-warn strong">${money(r.cost_impact_cents)}</span>` : r.cost_impact) },
    { key: 'schedule_impact', label: 'Schedule impact', filter: true, render: (r) => (r.schedule_impact === 'Yes' ? html`<span class="t-warn strong">${r.schedule_impact_days} days</span>` : r.schedule_impact) },
    { key: 'activity_code', label: 'Activity', render: (r) => (r.activity_code ? html`<span title="${r.activity_name}">${r.activity_code}</span>` : '') },
    { key: 'location', label: 'Location', filter: true, group: true, hidden: true },
    { key: 'spec_section', label: 'Spec', hidden: true },
    { key: 'drawing_ref', label: 'Drawing', hidden: true },
    { key: 'assignee', label: 'Assignee', hidden: true, filter: true },
    { key: 'created_by', label: 'Created by', hidden: true },
  ];
  const table = new DataTable(page.querySelector('[data-slot=table]'), { id: 'rfis', columns: cols, rows: [], searchPlaceholder: 'Search RFIs', onRowClick: (r) => openItem(r.id) });
  const drawTabs = () => { mount(page.querySelector('[data-slot=tabs]'), tabs(tabDefs(), tab)); table.setRows(rows.filter(tabDefs().find((t) => t.id === tab).f)); };
  drawTabs();
  page.querySelector('[data-slot=tabs]').addEventListener('click', (e) => { const b = e.target.closest('[data-tab]'); if (b) { tab = b.dataset.tab; setQuery({ tab }); drawTabs(); } });
  const refresh = async () => { rows = await api.get(`/api/projects/${pid}/rfis`); drawTabs(); };

  /** An RFI's drawer: question, answer, impacts, the work it affects, and edit/close buttons. */
  function openItem(id) {
    const r = rows.find((x) => x.id === id);
    if (!r) return;
    setQuery({ open: id });
    table.select(id);
    const dr = openDrawer({
      title: r.subject, wide: true,
      sub: html`<span class="tag tag-ajax">RFI ${String(r.number).padStart(3, '0')}</span>${r.overdue ? statusPill('Overdue') : statusPill(r.status)}<span>${r.days_open} ${r.days_open === 1 ? 'day' : 'days'} ${r.status === 'Open' ? 'open' : 'to answer'}</span>`,
      onClose: () => { setQuery({ open: null }); table.select(null); },
      body: html`
        ${r.status === 'Open' && r.activity_critical ? html`<div class="callout crit">${raw(icon('triangle-alert', 18))}<div><b>Waiting on this answer could delay the project.</b>
          <div class="small">${r.activity_code} ${r.activity_name} is on the critical path.</div></div></div>` : ''}
        <div><div class="section-title">Question</div><div class="quote">${r.question || '—'}</div></div>
        <div><div class="section-title">Answer</div>${r.answer ? html`<div class="quote">${r.answer}</div>` : html`<div class="muted">Not answered yet. Ball in court: <b>${r.ball_in_court || 'Unassigned'}</b>, due ${dateLong(r.due)}.</div>`}</div>
        <dl class="facts">
          <dt>Assignee</dt><dd>${r.assignee || '—'}</dd>
          <dt>Created</dt><dd>${dateLong(r.created)} by ${r.created_by}</dd>
          <dt>Due</dt><dd class="${r.overdue ? 't-crit strong' : ''}">${dateLong(r.due)}</dd>
          ${r.closed ? html`<dt>Closed</dt><dd>${dateLong(r.closed)}</dd>` : ''}
          <dt>Location</dt><dd>${r.location || '—'}</dd>
          <dt>Reference</dt><dd>${r.spec_section ? `Spec ${r.spec_section}` : ''} ${r.drawing_ref ? `Sheet ${r.drawing_ref}` : ''}</dd>
          <dt>Cost impact</dt><dd>${r.cost_impact}${r.cost_impact === 'Yes' ? `, ${money(r.cost_impact_cents)}` : ''}</dd>
          <dt>Schedule impact</dt><dd>${r.schedule_impact}${r.schedule_impact === 'Yes' ? `, ${r.schedule_impact_days} days` : ''}</dd>
          <dt>Linked activity</dt><dd>${r.activity_code ? html`<a href="#/p/${pid}/schedule?open=${r.activity_id}">${r.activity_code} ${r.activity_name}</a>` : '—'}</dd>
        </dl>
        ${write && r.status === 'Open' ? html`<form class="panel" data-answer style="padding:14px"><div class="section-title">${raw(icon('message-circle-question', 16))}Record the answer and close</div>
          <textarea class="textarea" name="answer" placeholder="Paste the design team's response"></textarea>
          <div class="row" style="margin-top:10px"><button class="btn" type="button" data-uc="Draft RFI response with Claude" data-uc-note="Suggest a response from the drawings and specs for the design team to confirm.">${raw(icon('sparkles', 15))}Suggest</button>
          <button class="btn btn-primary right">Answer &amp; close</button></div></form>` : ''}
        ${write && r.status === 'Closed' ? html`<div><button class="btn" data-reopen>${raw(icon('rotate-ccw', 15))}Reopen</button></div>` : ''}`,
    });
    dr.body.querySelector('[data-answer]')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const answer = e.target.answer.value.trim();
      if (!answer) { toast('Type the answer first.', 'warn'); return; }
      try { await api.patch(`/api/projects/${pid}/rfis/${id}`, { status: 'Closed', answer }); toast(`RFI ${r.number} closed`, 'ok'); await refresh(); openItem(id); } catch (err) { toast(err.message, 'crit'); }
    });
    dr.body.querySelector('[data-reopen]')?.addEventListener('click', async () => {
      await api.patch(`/api/projects/${pid}/rfis/${id}`, { status: 'Open' }); toast(`RFI ${r.number} reopened`); await refresh(); openItem(id);
    });
  }

  page.querySelector('[data-act=new]')?.addEventListener('click', async () => {
    let acts = [];
    if (can('schedule')) acts = (await api.get(`/api/projects/${pid}/schedule`)).activities.filter((a) => !a.actual_finish && !a.is_milestone);
    formModal({
      title: 'Create RFI', submitLabel: 'Send RFI', wide: true,
      fields: [
        { name: 'subject', label: 'Subject', required: true, span: 2 },
        { name: 'question', label: 'Question', type: 'textarea', required: true, span: 2, rows: 5 },
        { name: 'assignee', label: 'Send to', type: 'select', options: DESIGN.map((d) => [d, d]) },
        { name: 'location', label: 'Location', placeholder: 'Level 2, grid C-4' },
        { name: 'spec_section', label: 'Spec section' },
        { name: 'drawing_ref', label: 'Drawing / sheet' },
        { name: 'activity_id', label: 'Holding up activity', type: 'select', numeric: true, span: 2, options: [['', 'None'], ...acts.map((a) => [a.id, `${a.code} ${a.name}${a.is_critical ? ' (critical)' : ''}`])] },
        { name: 'cost_impact', label: 'Cost impact', type: 'select', options: [['TBD', 'TBD'], ['No', 'No'], ['Yes', 'Yes']] },
        { name: 'schedule_impact', label: 'Schedule impact', type: 'select', options: [['TBD', 'TBD'], ['No', 'No'], ['Yes', 'Yes']] },
      ],
      onSubmit: async (v) => {
        const created = await api.post(`/api/projects/${pid}/rfis`, v);
        toast(`RFI ${String(created.number).padStart(3, '0')} sent to ${created.ball_in_court}`, 'ok');
        tab = 'open';
        await refresh();
        openItem(created.id);
      },
    });
  });

  if (ctx.route.query.open) {
    const r = rows.find((x) => x.id === Number(ctx.route.query.open));
    if (r && !tabDefs().find((t) => t.id === tab).f(r)) { tab = 'all'; drawTabs(); }
    openItem(Number(ctx.route.query.open));
  }
  if (ctx.route.query.new && write) page.querySelector('[data-act=new]').click();
}
