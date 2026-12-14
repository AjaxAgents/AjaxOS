// ============================================================================
// Monthly Scorecard: the deliverables each project owes the region every month.
//
// ELI5: a checklist per project per month (schedule update, cost review, RFI and
// submittal health report, client report...). Tick an item once the team has
// verified it exists, move its due date, leave a note or link. History shows
// how past months ended; Regional lines up every project for one month.
// Where AjaxOS already holds proof (a saved health review, a saved status
// report) it shows that next to the item, but never ticks it for you.
// Rules SC-1..3 live in services/scorecard.py.
// ============================================================================

import { api } from '../core/api.js';
import { date, html, mount, raw } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { can, state } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { confirmDialog, downloadFile, openModal, toCsv, toast } from '../ui/overlay.js';

const VIEWS = [['items', 'Checklist'], ['history', 'History'], ['regional', 'Regional']];
/** This month as '2026-12'. */
const thisMonth = () => new Date().toISOString().slice(0, 7);
/** '2026-12' -> 'December 2026'. */
const monthName = (m) => new Date(`${m}-15T12:00:00`).toLocaleDateString(undefined, { month: 'long', year: 'numeric' });

/** The Monthly Scorecard page: this project's checklist for a month, its score, month-by-month history and the regional view. */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('scorecard', 'write');
  const editList = ['admin', 'executive'].includes(state.user.role);
  let month = /^\d{4}-\d{2}$/.test(ctx.route.query.month || '') ? ctx.route.query.month : thisMonth();
  let view = VIEWS.some(([v]) => v === ctx.route.query.view) ? ctx.route.query.view : 'items';
  let data = await api.get(`/api/projects/${pid}/scorecard?month=${month}`);
  if (!ctx.isCurrent()) return;

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      <input type="month" class="input" data-act="month" value="${month}" style="width:170px" aria-label="Reporting month">
      <button class="btn" data-act="export">${raw(icon('download', 16))}Export CSV</button>
      ${editList ? html`<button class="btn btn-primary" data-act="add">${raw(icon('plus', 16))}Add deliverable</button>` : ''}` })}
    <div class="toolbar"><div class="btn-group" role="group" aria-label="View" data-slot="views"></div></div>
    <section class="panel kpi-strip" data-slot="kpis"></section>
    <div data-slot="body" style="margin-top:14px"></div></div>`);
  const page = ctx.main.querySelector('.page');
  const body = page.querySelector('[data-slot=body]');

  /** Draw the view buttons and the score strip at the top. */
  function drawFrame() {
    mount(page.querySelector('[data-slot=views]'), html`${VIEWS.map(([v, label]) => html`<button class="btn btn-sm" data-view="${v}" aria-pressed="${v === view}">${label}</button>`)}`);
    const s = data.stats;
    mount(page.querySelector('[data-slot=kpis]'), html`
      <div class="kpi"><span class="kpi-label">Completion</span><span class="kpi-value">${s.rate}%</span><span class="kpi-sub">${monthName(month)}</span></div>
      <div class="kpi"><span class="kpi-label">Completed</span><span class="kpi-value">${s.done} / ${s.total}</span><span class="kpi-sub">verified by the team</span></div>
      <div class="kpi"><span class="kpi-label">Overdue</span><span class="kpi-value ${s.overdue ? 't-crit' : ''}">${s.overdue}</span><span class="kpi-sub">as of today</span></div>
      <div class="kpi"><span class="kpi-label">Outstanding</span><span class="kpi-value">${s.outstanding}</span><span class="kpi-sub">not yet complete</span></div>`);
  }

  /** Draw the checklist by category, each item with its due date, status, tick box and note. */
  function drawItems() {
    mount(body, html`${data.categories.map((cat) => {
      const rows = data.items.filter((i) => i.category === cat);
      if (!rows.length) return '';
      const cs = data.by_category[cat];
      return html`<section class="panel sc-cat"><div class="panel-head"><h3>${cat}</h3><span class="small muted">${cs.done} of ${cs.total} complete</span>
          <div class="sc-progress right" title="${cs.rate}% complete"><i style="width:${cs.rate}%"></i></div></div>
        <div style="overflow:auto"><table class="dt sc-table"><thead><tr><th style="width:56px">Done</th><th>Deliverable</th><th style="width:160px">Due</th><th style="width:112px">Status</th><th style="width:140px">Completed</th><th style="width:30%">Notes / link / follow-up</th>${editList ? html`<th style="width:44px"></th>` : ''}</tr></thead><tbody>
        ${rows.map((r) => html`<tr data-item="${r.item_id}">
          <td><input type="checkbox" class="sc-check" data-f="done" ${r.done ? 'checked' : ''} ${write ? '' : 'disabled'} aria-label="${r.title} complete"></td>
          <td><div class="strong">${r.title}</div><div class="small muted">${r.source || 'Custom'}</div>
            ${r.evidence ? html`<div class="small t-ok">${raw(icon('circle-check', 12))} ${r.evidence}</div>` : ''}</td>
          <td>${write ? html`<input type="date" class="input input-sm" data-f="due" value="${r.due}" aria-label="Due date for ${r.title}">` : date(r.due)}</td>
          <td>${statusPill(r.status, r.status === 'Pending' ? 'info' : undefined)}</td>
          <td class="small muted">${r.completed_at ? html`${date(r.completed_at.slice(0, 10))}<div>${r.completed_by}</div>` : '—'}</td>
          <td>${write ? html`<input type="text" class="input input-sm" data-f="note" maxlength="500" value="${r.note}" placeholder="Owner, evidence link, exception…" aria-label="Notes for ${r.title}">` : html`<span class="small">${r.note}</span>`}</td>
          ${editList ? html`<td><button class="btn btn-ghost btn-icon btn-sm" data-retire="${r.item_id}" aria-label="Retire ${r.title}" title="Retire for every project">${raw(icon('trash-2', 14))}</button></td>` : ''}
        </tr>`)}</tbody></table></div></section>`;
    })}
    <div class="small muted" style="margin:4px 2px">Suggested due days are editable defaults, not approved company deadlines. Complete means the team verified the deliverable, not that the project is healthy.</div>`);
  }

  /** Draw the month-by-month scores for this project. */
  async function drawHistory() {
    const rows = await api.get(`/api/projects/${pid}/scorecard-history`);
    if (!ctx.isCurrent() || view !== 'history') return;
    mount(body, html`<section class="panel"><div class="panel-head">${raw(icon('history', 17))}<h3>Month by month</h3><span class="small muted right">${ctx.project.number} ${ctx.project.name}</span></div>
      <table class="dt"><thead><tr><th>Month</th><th class="num">Completed</th><th style="width:30%">Completion</th><th class="num">Overdue now*</th><th></th></tr></thead><tbody>
      ${rows.map((h) => html`<tr><td class="strong">${monthName(h.month)}</td><td class="num">${h.done} / ${h.total}</td>
        <td><div class="row" style="gap:8px"><div class="sc-progress" style="flex:1"><i style="width:${h.rate}%"></i></div><b class="small">${h.rate}%</b></div></td>
        <td class="num ${h.overdue ? 't-crit' : ''}">${h.overdue}</td><td class="num"><button class="btn btn-sm" data-open-month="${h.month}">Open</button></td></tr>`)}
      </tbody></table><div class="small muted panel-body">*Overdue is counted as of today, not frozen at month end.</div></section>`);
  }

  /** Draw every project's score for the month side by side. */
  async function drawRegional() {
    const r = await api.get(`/api/scorecard/regional?month=${month}`);
    if (!ctx.isCurrent() || view !== 'regional') return;
    mount(body, html`<section class="panel"><div class="panel-head">${raw(icon('layout-grid', 17))}<h3>Every project, ${monthName(month)}</h3><span class="small muted right">Projects you can open</span></div>
      <div style="overflow:auto"><table class="dt"><thead><tr><th>Project</th><th>PM</th><th class="num">Completed</th><th style="width:18%">Completion</th>
        ${r.categories.map((c) => html`<th class="num">${c}</th>`)}<th class="num">Overdue</th><th></th></tr></thead><tbody>
      ${r.projects.map((p) => html`<tr class="${p.project_id === pid ? 'sel' : ''}"><td><b>${p.number}</b> ${p.name}</td><td>${p.project_manager}</td><td class="num">${p.done} / ${p.total}</td>
        <td><div class="row" style="gap:8px"><div class="sc-progress" style="flex:1"><i style="width:${p.rate}%"></i></div><b class="small">${p.rate}%</b></div></td>
        ${r.categories.map((c) => html`<td class="num">${p.by_category[c]}%</td>`)}
        <td class="num ${p.overdue ? 't-crit strong' : ''}">${p.overdue}</td>
        <td class="num"><a class="btn btn-sm" href="${projectLink(p.project_id, 'scorecard', { month })}">Open</a></td></tr>`)}
      </tbody></table></div></section>`);
  }

  /** Re-fetch this month's scorecard and redraw. */
  async function reload() {
    data = await api.get(`/api/projects/${pid}/scorecard?month=${month}`);
    if (!ctx.isCurrent()) return;
    drawFrame();
    if (view === 'items') drawItems(); else if (view === 'history') await drawHistory(); else await drawRegional();
  }
  await reload();

  /** Save a change to one checklist item and update its row and the score. */
  async function save(tr, changes) {
    try {
      const row = await api.patch(`/api/projects/${pid}/scorecard/${month}/${tr.dataset.item}`, changes);
      Object.assign(data.items.find((i) => i.item_id === row.item_id), row);
      if ('done' in changes || 'due' in changes) await reload();
    } catch (err) { toast(err.message, 'crit'); await reload(); }
  }

  page.addEventListener('change', async (e) => {
    if (e.target.matches('[data-act=month]')) {
      if (!/^\d{4}-\d{2}$/.test(e.target.value)) return;
      month = e.target.value;
      setQuery({ month: month === thisMonth() ? null : month });
      await reload();
      return;
    }
    const f = e.target.dataset.f;
    const tr = e.target.closest('tr[data-item]');
    if (!f || !tr || !write) return;
    if (f === 'done') await save(tr, { done: e.target.checked });
    if (f === 'due') await save(tr, e.target.value ? { due: e.target.value } : { clear_due: true });
    if (f === 'note') { await save(tr, { note: e.target.value }); toast('Note saved', 'ok', 1500); }
  });

  page.addEventListener('click', async (e) => {
    const v = e.target.closest('[data-view]');
    if (v) { view = v.dataset.view; setQuery({ view: view === 'items' ? null : view }); await reload(); return; }
    const om = e.target.closest('[data-open-month]');
    if (om) { month = om.dataset.openMonth; view = 'items'; page.querySelector('[data-act=month]').value = month; setQuery({ month, view: null }); await reload(); return; }
    const ret = e.target.closest('[data-retire]');
    if (ret) {
      const it = data.items.find((i) => String(i.item_id) === ret.dataset.retire);
      if (!(await confirmDialog({ title: `Retire "${it.title}"?`, message: 'It disappears from every project from now on. Past months keep their records.', confirm: 'Retire', danger: true }))) return;
      await api.del(`/api/scorecard/items/${it.item_id}`);
      await reload();
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'export') {
      const rows = await api.get(`/api/scorecard/export?month=${month}`);
      const cols = ['project', 'month', 'category', 'deliverable', 'due', 'status', 'completed_at', 'completed_by', 'note'];
      downloadFile(`scorecard_${month}.csv`, toCsv([cols, ...rows.map((r) => cols.map((k) => r[k]))]));
    } else if (act === 'add') {
      openModal({
        title: 'Add a recurring deliverable',
        body: html`<div class="col" style="gap:12px">
          <label class="field"><span class="label">Deliverable</span><input class="input" data-n="title" maxlength="120" autofocus></label>
          <label class="field"><span class="label">Category</span><select class="select" data-n="category">${data.categories.map((c) => html`<option>${c}</option>`)}</select></label>
          <label class="field"><span class="label">Default due day of the month (1-31)</span><input class="input" type="number" min="1" max="31" value="10" data-n="due_day"></label>
          <div class="small muted">Added to every project from this month on.</div></div>`,
        actions: [{ label: 'Cancel' }, {
          label: 'Add for all projects', kind: 'primary', onClick: async (close, root) => {
            const v = (n) => root.querySelector(`[data-n=${n}]`).value;
            try { await api.post('/api/scorecard/items', { title: v('title'), category: v('category'), due_day: Number(v('due_day')) }); } catch (err) { toast(err.message, 'crit'); return false; }
            toast('Deliverable added', 'ok');
            await reload();
            return true;
          },
        }],
      });
    }
  });
}

/** Small version for the Project Home widget. */
export function scorecardWidget(d, pid) {
  if (!d) return html`<div class="empty small">Scorecard unavailable.</div>`;
  const s = d.stats;
  const next = d.items.filter((i) => !i.done).sort((a, b) => a.due.localeCompare(b.due)).slice(0, 5);
  return html`<div class="panel-body" style="padding-bottom:6px"><div class="row" style="gap:12px">
      <div class="kpi"><span class="kpi-value">${s.rate}%</span><span class="kpi-sub">${s.done} of ${s.total} done, ${monthName(d.month)}</span></div>
      <div class="grow"><div class="sc-progress"><i style="width:${s.rate}%"></i></div>
        <div class="row small" style="gap:12px;margin-top:6px">${d.categories.map((c) => html`<span class="muted">${c.split(' ')[0]} <b>${d.by_category[c].done}/${d.by_category[c].total}</b></span>`)}</div></div></div></div>
    ${next.length ? html`<div class="w-list">${next.map((i) => html`<a class="w-row" href="${projectLink(pid, 'scorecard')}">${statusPill(i.status, i.status === 'Pending' ? 'info' : undefined)}
      <div class="w-main"><b>${i.title}</b><small>${i.category}</small></div><div class="w-side ${i.status === 'Overdue' ? 't-crit' : ''}">due ${date(i.due)}</div></a>`)}</div>`
      : html`<div class="empty small">${raw(icon('circle-check', 20))}Everything is in for ${monthName(d.month)}.</div>`}`;
}

