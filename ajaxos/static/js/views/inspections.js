// ============================================================================
// Inspections: requests to the building department (AHJ) and their results.
//
// ELI5: before work gets covered up (drywall over pipes, concrete over rebar),
// the city inspector has to sign it off. This page lists what's coming up, what
// passed or failed, and has a one-click link to the jurisdiction's own portal,
// which is still where the official request is made. AjaxOS keeps the record,
// ties each inspection to its schedule activity, and suggests what to request next.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, dateLong, dow, html, iso, mount, parseDate, raw, relDays, todayIso } from '../core/dom.js';
import { can } from '../core/store.js';
import { pageHead, statusPill, tabs } from '../shell/page.js';
import { formModal } from '../ui/form.js';
import { icon } from '../ui/icons.js';
import { openDrawer, toast } from '../ui/overlay.js';

const STATUSES = ['Draft', 'Requested', 'Scheduled', 'Passed', 'Partial', 'Failed', 'Cancelled'];
const DISCIPLINES = ['Building', 'Electrical', 'Plumbing', 'Mechanical', 'Fire', 'Site'];

/** The Inspections page: a project's inspections with their status and AHJ portal link, plus request/schedule/result actions. */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('inspections', 'write');
  let data = await api.get(`/api/projects/${pid}/inspections`);
  if (!ctx.isCurrent()) return;
  let tab = 'upcoming';

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      ${data.ahj?.portal_url ? html`<a class="btn" href="${data.ahj.portal_url}" target="_blank" rel="noopener">${raw(icon('external-link', 16))}Open AHJ portal</a>` : ''}
      ${write ? html`<button class="btn btn-primary" data-act="new">${raw(icon('plus', 16))}Request inspection</button>` : ''}` })}
    <div class="split">
      <div><div data-slot="tabs"></div><div data-slot="list"></div></div>
      <aside class="col" style="gap:14px" data-slot="side"></aside>
    </div></div>`);
  const page = ctx.main.querySelector('.page');

  const groups = () => {
    const rows = data.inspections;
    return [
      { id: 'upcoming', label: 'Upcoming', f: (i) => ['Requested', 'Scheduled'].includes(i.status) },
      { id: 'draft', label: 'To request', f: (i) => i.status === 'Draft' },
      { id: 'results', label: 'Results', f: (i) => ['Passed', 'Partial', 'Failed'].includes(i.status) },
      { id: 'all', label: 'All', f: () => true },
    ].map((g) => ({ ...g, count: rows.filter(g.f).length }));
  };

  const draw = () => {
    const g = groups();
    mount(page.querySelector('[data-slot=tabs]'), tabs(g, tab));
    const list = data.inspections.filter(g.find((x) => x.id === tab).f)
      .sort((a, b) => (tab === 'results' ? -1 : 1) * String(a.scheduled_date || '9').localeCompare(String(b.scheduled_date || '9')));
    mount(page.querySelector('[data-slot=list]'), list.length ? html`<div class="panel"><div class="w-list">${list.map((i) => html`
      <button class="w-row insp-row" data-id="${i.id}">
        <div class="w-date">${i.scheduled_date ? html`<b>${parseDate(i.scheduled_date).getDate()}</b><small>${dow(i.scheduled_date)} ${parseDate(i.scheduled_date).toLocaleString('en-US', { month: 'short' })}</small>` : html`<small>No date</small>`}</div>
        <div class="w-main"><b>${i.inspection_type}</b><small>${i.discipline}<span class="sep"></span>${i.location || '—'}${i.activity_code ? html`<span class="sep"></span>${i.activity_code}` : ''}${i.scheduled_date && ['Requested', 'Scheduled'].includes(i.status) ? html`<span class="sep"></span>${relDays(i.scheduled_date)}${i.time_window ? `, ${i.time_window}` : ''}` : ''}</small></div>
        ${i.confirmation ? html`<span class="tag">${i.confirmation}</span>` : ''}
        ${statusPill(i.status)}</button>`)}</div></div>` : html`<div class="panel"><div class="empty">${raw(icon('clipboard-check', 26))}Nothing here.</div></div>`);

    const results = data.inspections.filter((i) => ['Passed', 'Partial', 'Failed'].includes(i.status));
    const passed = results.filter((i) => i.status === 'Passed').length;
    mount(page.querySelector('[data-slot=side]'), html`
      ${data.ahj ? html`<section class="panel"><div class="panel-head">${raw(icon('landmark', 17))}<h3>Building department</h3></div><div class="panel-body col" style="gap:8px">
        <b>${data.ahj.name}</b><span class="muted small">${data.ahj.jurisdiction}</span>
        ${data.ahj.phone ? html`<span class="row small">${raw(icon('phone', 14))}${data.ahj.phone}</span>` : ''}
        <span class="row small">${raw(icon('file-text', 14))}Permit ${data.inspections[0]?.permit_number || '—'}</span>
        <a class="btn btn-primary" href="${data.ahj.portal_url}" target="_blank" rel="noopener" style="margin-top:6px">${raw(icon('external-link', 16))}Schedule in the AHJ portal</a>
        <button class="btn" data-uc="Automatic inspection requests" data-uc-note="Submit inspection requests to the AHJ portal straight from AjaxOS and pull results back, where the jurisdiction allows it.">${raw(icon('send', 16))}Request automatically</button>
      </div></section>` : ''}
      <section class="panel"><div class="panel-head">${raw(icon('gauge', 17))}<h3>First-time pass rate</h3></div><div class="panel-body">
        <div class="kpi"><span class="kpi-value">${results.length ? Math.round((passed / results.length) * 100) : '—'}%</span><span class="kpi-sub">${passed} of ${results.length} inspections passed first time</span></div></div></section>
      <div class="callout"><span>${raw(icon('info', 17))}</span><div class="small">"To request" lists inspections whose schedule activity finishes in the next few weeks, so nothing gets covered up before it's inspected.</div></div>`);
  };
  draw();

  const openItem = (id) => {
    const i = data.inspections.find((x) => x.id === id);
    const dr = openDrawer({
      title: i.inspection_type, sub: html`${statusPill(i.status)}<span>${i.discipline}</span>${i.confirmation ? html`<span class="tag">${i.confirmation}</span>` : ''}`,
      body: html`
        ${i.status === 'Failed' ? html`<div class="callout crit">${raw(icon('circle-x', 18))}<div><b>Failed</b><div class="small">${i.result_notes}</div></div></div>` : ''}
        <dl class="facts">
          <dt>Permit</dt><dd>${i.permit_number || '—'}</dd>
          <dt>AHJ</dt><dd>${i.ahj_name || '—'}</dd>
          <dt>Location</dt><dd>${i.location || '—'}</dd>
          <dt>Requested</dt><dd>${dateLong(i.requested_date)}</dd>
          <dt>Scheduled</dt><dd>${dateLong(i.scheduled_date)} ${i.time_window || ''}</dd>
          <dt>Inspector</dt><dd>${i.inspector || '—'}</dd>
          <dt>Result notes</dt><dd>${i.result_notes || '—'}</dd>
          <dt>Activity</dt><dd>${i.activity_code ? html`<a href="#/p/${pid}/schedule?open=${i.activity_id}">${i.activity_code} ${i.activity_name}</a>` : '—'}</dd>
        </dl>
        ${write ? html`<form class="panel" data-upd style="padding:14px"><div class="section-title">${raw(icon('pencil', 16))}Update</div><div class="form-grid">
          <div class="field"><label>Status</label><select class="select" name="status">${STATUSES.map((s) => html`<option ${s === i.status ? 'selected' : ''}>${s}</option>`)}</select></div>
          <div class="field"><label>Date</label><input class="input" type="date" name="scheduled_date" value="${i.scheduled_date || ''}"></div>
          <div class="field"><label>Confirmation #</label><input class="input" name="confirmation" value="${i.confirmation}"></div>
          <div class="field"><label>Inspector</label><input class="input" name="inspector" value="${i.inspector}"></div>
          <div class="field span-2"><label>Result notes</label><textarea class="textarea" name="result_notes" rows="3">${i.result_notes}</textarea></div></div>
          <div class="row" style="margin-top:12px">${i.portal_url ? html`<a class="btn" href="${i.portal_url}" target="_blank" rel="noopener">${raw(icon('external-link', 15))}AHJ portal</a>` : ''}<button class="btn btn-primary right">Save</button></div></form>` : ''}`,
    });
    dr.body.querySelector('[data-upd]')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const f = e.target;
      try {
        await api.patch(`/api/projects/${pid}/inspections/${id}`, { status: f.status.value, scheduled_date: f.scheduled_date.value || null, confirmation: f.confirmation.value, inspector: f.inspector.value, result_notes: f.result_notes.value });
        toast('Inspection updated', 'ok');
        data = await api.get(`/api/projects/${pid}/inspections`); draw(); dr.close();
      } catch (err) { toast(err.message, 'crit'); }
    });
  };

  page.addEventListener('click', async (e) => {
    const t = e.target.closest('[data-tab]');
    if (t) { tab = t.dataset.tab; draw(); return; }
    const r = e.target.closest('.insp-row');
    if (r) { openItem(Number(r.dataset.id)); return; }
    if (e.target.closest('[data-act=new]')) {
      let acts = [];
      if (can('schedule')) acts = (await api.get(`/api/projects/${pid}/schedule`)).activities.filter((a) => !a.actual_finish && !a.is_milestone);
      formModal({
        title: 'Request inspection', submitLabel: 'Save request',
        intro: html`<div class="callout small">${raw(icon('info', 16))}<span>Save the request here, then place it in the AHJ portal and paste the confirmation number back. Automatic submission is on the build list.</span></div>`,
        fields: [
          { name: 'inspection_type', label: 'Inspection', required: true, span: 2, placeholder: 'In-wall rough - Level 3' },
          { name: 'discipline', label: 'Discipline', type: 'select', options: DISCIPLINES.map((d) => [d, d]) },
          { name: 'location', label: 'Location' },
          { name: 'scheduled_date', label: 'Requested date', type: 'date', value: iso(addDays(todayIso(), 1)) },
          { name: 'time_window', label: 'Time', type: 'select', options: [['AM', 'Morning'], ['PM', 'Afternoon'], ['Any', 'Any time']] },
          { name: 'activity_id', label: 'For activity', type: 'select', numeric: true, span: 2, options: [['', 'None'], ...acts.map((a) => [a.id, `${a.code} ${a.name}`])] },
        ],
        onSubmit: async (v) => {
          const created = await api.post(`/api/projects/${pid}/inspections`, { ...v, status: 'Requested' });
          toast(`Saved. Now schedule "${created.inspection_type}" in the AHJ portal.`, 'ok', 5000);
          data = await api.get(`/api/projects/${pid}/inspections`); tab = 'upcoming'; draw();
          if (data.ahj?.portal_url) window.open(data.ahj.portal_url, '_blank', 'noopener');
        },
      });
    }
  });
}
