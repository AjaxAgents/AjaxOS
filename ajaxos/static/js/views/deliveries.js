// ============================================================================
// Deliveries: the gate board, with the Granted booking rules built in.
//
// ELI5: each column is a gate, each row an hour the gate is open. Every booked
// truck is a card in its slot (green = approved, amber = needs review, grey =
// arrived). Book a delivery and the form checks the rules AS YOU TYPE - 48 hours'
// notice, gate open that day, room in the slot, material for upcoming work - and
// tells you exactly what's wrong and how to fix it before you submit.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, date, dateFull, debounce, dow, html, iso, mount, parseDate, raw, todayIso } from '../core/dom.js';
import { setQuery } from '../core/router.js';
import { can, getPref, setPref } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { formModal } from '../ui/form.js';
import { icon } from '../ui/icons.js';
import { openDrawer, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const TONE = { Approved: 'ok', 'Needs review': 'warn', Rejected: 'crit', Arrived: 'done', 'No-show': 'crit', Cancelled: 'done' };

/**
 * The Deliveries page: a day's gate-by-hour board and list, booking with the delivery rules checked live, and
 * approve/arrived buttons.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('deliveries', 'write');
  let day = ctx.route.query.date || todayIso();
  let view = getPref('deliveries:view', 'board');
  let data;
  const load = async () => {
    data = await api.get(`/api/projects/${pid}/deliveries?start=${iso(addDays(todayIso(), -14))}&end=${iso(addDays(todayIso(), 21))}`);
  };
  await load();
  if (!ctx.isCurrent()) return;

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { sub: html`Gate hours ${data.rules.gate_open}–${data.rules.gate_close}<span class="sep"></span>${data.rules.min_notice_hours} hours' notice<span class="sep"></span>Max ${data.rules.max_pallets} pallets per truck without review`,
      actions: html`
        <button class="btn" data-uc="Gate pass scanner" data-uc-note="Scan QR gate passes at the gate (from the Granted app): green to admit, red to turn away.">${raw(icon('scan-search', 16))}Gate scanner</button>
        <button class="btn" data-uc="Delivery rules and gate settings">${raw(icon('settings', 16))}Rules</button>
        ${write ? html`<button class="btn btn-primary" data-act="new">${raw(icon('plus', 16))}Book delivery</button>` : ''}` })}
    <div class="toolbar">
      <button class="btn btn-icon" data-shift="-1" aria-label="Previous day">${raw(icon('chevron-left', 18))}</button>
      <button class="btn" data-act="today">Today</button>
      <button class="btn btn-icon" data-shift="1" aria-label="Next day">${raw(icon('chevron-right', 18))}</button>
      <h2 data-slot="day" style="margin:0 8px"></h2>
      <div class="btn-group right" role="group"><button class="btn" data-view="board" aria-pressed="${view === 'board'}">${raw(icon('layout-grid', 16))}Gate board</button>
        <button class="btn" data-view="list" aria-pressed="${view === 'list'}">${raw(icon('list-todo', 16))}List</button></div>
    </div>
    <div class="dv-week" data-slot="week"></div>
    <div data-slot="body"></div></div>`);
  const page = ctx.main.querySelector('.page');

  const draw = () => {
    page.querySelector('[data-slot=day]').textContent = dateFull(day);
    // A week strip with counts per day (click to jump).
    const monday = addDays(day, -((parseDate(day).getDay() + 6) % 7));
    const week = [...Array(7)].map((_, i) => addDays(monday, i));
    mount(page.querySelector('[data-slot=week]'), html`${week.map((d) => {
      const k = iso(d);
      const list = data.deliveries.filter((x) => x.delivery_date === k && x.status !== 'Cancelled');
      const review = list.filter((x) => x.status === 'Needs review').length;
      return html`<button class="dv-wday ${k === day ? 'cur' : ''} ${k === todayIso() ? 'today' : ''}" data-day="${k}"><small>${dow(d)} ${d.getDate()}</small>
        <b>${list.length}</b><span>${review ? html`<i class="dot dot-warn"></i>${review} to review` : list.length ? 'trucks' : 'none'}</span></button>`;
    })}`);
    const todays = data.deliveries.filter((x) => x.delivery_date === day);
    const body = page.querySelector('[data-slot=body]');
    if (view === 'list') {
      new DataTable(body, {
        id: 'deliveries', rows: data.deliveries, searchPlaceholder: 'Search material, company', sort: { key: 'delivery_date', dir: 'asc' },
        columns: [
          { key: 'delivery_date', label: 'Date', render: (x) => date(x.delivery_date), group: true },
          { key: 'slot_start', label: 'Slot', render: (x) => `${x.slot_start}–${x.slot_end}` },
          { key: 'gate', label: 'Gate', filter: true },
          { key: 'company', label: 'Company', filter: true, group: true },
          { key: 'material', label: 'Material' },
          { key: 'pallets', label: 'Pallets', num: true },
          { key: 'zone', label: 'Laydown', filter: true },
          { key: 'activity_code', label: 'For activity', render: (x) => html`<span title="${x.activity_name || ''}">${x.activity_code || ''}</span>` },
          { key: 'status', label: 'Status', filter: true, render: (x) => statusPill(x.status) },
          { key: 'contact_name', label: 'Driver contact', hidden: true },
        ],
        onRowClick: (x) => openItem(x.id),
      });
      return;
    }
    const open = Number(data.rules.gate_open.slice(0, 2)), close = Number(data.rules.gate_close.slice(0, 2));
    const hours = [...Array(close - open)].map((_, i) => `${String(open + i).padStart(2, '0')}:00`);
    const weekend = !data.rules.work_days.includes(dow(day));
    mount(body, html`<div class="panel dv-board" style="--gates:${data.gates.length}">
      <div class="dv-head"><div></div>${data.gates.map((g) => html`<div><b>${g}</b><small>${data.rules.trucks_per_slot[g]} ${data.rules.trucks_per_slot[g] === 1 ? 'truck' : 'trucks'} per hour</small></div>`)}</div>
      ${weekend ? html`<div class="empty">${raw(icon('lock', 24))}The gate is closed on ${dow(day)}s.</div>` : hours.map((h) => html`<div class="dv-row">
        <div class="dv-time">${h}</div>
        ${data.gates.map((g) => {
          const here = todays.filter((x) => x.gate === g && x.slot_start === h && x.status !== 'Cancelled');
          const live = here.filter((x) => ['Approved', 'Needs review', 'Arrived'].includes(x.status)).length;
          const cap = data.rules.trucks_per_slot[g];
          return html`<div class="dv-slot ${live >= cap ? 'full' : ''}" data-slot-gate="${g}" data-slot-time="${h}">
            ${here.map((x) => html`<button class="dv-card ${TONE[x.status] || ''}" data-id="${x.id}"><b>${x.material}</b><span>${x.company}</span>
              <span class="dv-meta">${x.pallets} pallets<span class="sep"></span>${x.zone}${x.activity_code ? html`<span class="sep"></span>${x.activity_code}` : ''}</span>
              <span class="dv-status">${x.status}</span></button>`)}
            ${write && live < cap ? html`<button class="dv-add" data-book="${g}|${h}" aria-label="Book ${g} at ${h}">${raw(icon('plus', 14))}</button>` : ''}
          </div>`;
        })}</div>`)}</div>
      <div class="g-legend small muted"><span><i class="lg-bar" style="background:var(--ok)"></i>Approved</span><span><i class="lg-bar" style="background:#D99A1E"></i>Needs review</span>
        <span><i class="lg-bar" style="background:var(--crit)"></i>Rejected / no-show</span><span><i class="lg-bar" style="background:var(--series-ref)"></i>Arrived</span><span>Striped slot = full</span></div>`);
  };
  draw();

  /** A delivery's drawer: its details, the rule checks and status buttons. */
  function openItem(id) {
    const x = data.deliveries.find((d) => d.id === id);
    if (!x) return;
    const actions = write ? html`
      ${x.status === 'Needs review' ? html`<button class="btn btn-danger" data-status="Rejected">Reject</button><button class="btn btn-primary" data-status="Approved">Approve</button>` : ''}
      ${x.status === 'Approved' && x.delivery_date <= todayIso() ? html`<button class="btn" data-status="No-show">No-show</button><button class="btn btn-primary" data-status="Arrived">Mark arrived</button>` : ''}
      ${['Approved', 'Needs review'].includes(x.status) ? html`<button class="btn btn-ghost" data-status="Cancelled">Cancel booking</button>` : ''}` : '';
    const dr = openDrawer({
      title: x.material, sub: html`${statusPill(x.status)}<span>${date(x.delivery_date)} ${x.slot_start}–${x.slot_end}</span><span>${x.gate}</span>`,
      actions,
      body: html`
        ${(x.flags || []).length ? html`<div class="callout warn">${raw(icon('triangle-alert', 18))}<div><b>Flagged by the booking rules</b>${x.flags.map((f) => html`<div class="small"><b>${f.code}</b> ${f.message}</div>`)}</div></div>` : ''}
        <dl class="facts">
          <dt>Company</dt><dd>${x.company}</dd>
          <dt>Pallets</dt><dd>${x.pallets}</dd>
          <dt>Laydown zone</dt><dd>${x.zone || '—'}</dd>
          <dt>For activity</dt><dd>${x.activity_code ? html`<a href="#/p/${pid}/schedule?open=${x.activity_id}">${x.activity_code} ${x.activity_name}</a>` : '—'}</dd>
          <dt>Driver contact</dt><dd>${x.contact_name} ${x.contact_phone}</dd>
          <dt>Notes</dt><dd>${x.notes || '—'}</dd>
        </dl>
        <button class="btn" data-uc="QR gate pass" data-uc-note="Email the driver a QR gate pass and show it here, as the Granted app does.">${raw(icon('send', 15))}Send gate pass</button>`,
    });
    dr.root.querySelectorAll('[data-status]').forEach((b) => b.addEventListener('click', async () => {
      try {
        await api.patch(`/api/projects/${pid}/deliveries/${id}`, { status: b.dataset.status });
        toast(`${x.material}: ${b.dataset.status}`, 'ok');
        dr.close(); await load(); draw();
      } catch (err) { toast(err.message, 'crit'); }
    }));
  }

  const book = (prefill = {}) => {
    const look = data.lookahead;
    const fields = [
      { name: 'activity_id', label: 'For look-ahead activity', type: 'select', numeric: true, required: true, span: 2,
        options: [['', 'Choose the work this material is for'], ...look.map((a) => [a.id, `${a.code} ${a.name} (starts ${date(a.start)})`])] },
      { name: 'company', label: 'Company', required: true, list: [...new Set(look.map((a) => a.responsible))] },
      { name: 'material', label: 'Material', required: true },
      { name: 'delivery_date', label: 'Date', type: 'date', required: true, value: prefill.date || iso(addDays(todayIso(), 3)) },
      { name: 'slot_start', label: 'Time slot', type: 'select', value: prefill.time || '07:00', options: [...Array(10)].map((_, i) => { const h = `${String(6 + i).padStart(2, '0')}:00`; return [h, h]; }) },
      { name: 'gate', label: 'Gate', type: 'select', value: prefill.gate || data.gates[0], options: data.gates.map((g) => [g, g]) },
      { name: 'zone', label: 'Laydown zone', type: 'select', options: data.zones.map((z) => [z, z]) },
      { name: 'pallets', label: 'Pallets', type: 'number', min: 0, value: 4 },
      { name: 'contact_name', label: 'Driver / contact', required: true },
      { name: 'contact_phone', label: 'Contact phone', required: true, placeholder: '813-555-0100' },
      { name: 'early_reason', label: 'Reason for arriving early (only if more than 7 days before install)', span: 2 },
    ];
    let result = null;
    const check = debounce(async (v, form) => {
      const slot = form.querySelector('[data-slot=extra]');
      if (!v.delivery_date) return;
      try {
        result = await api.post(`/api/projects/${pid}/deliveries/check`, { pallets: 0, ...v });
        mount(slot, html`<div class="rules ${result.outcome === 'Approved' ? 'ok' : result.outcome === 'Rejected' ? 'crit' : 'warn'}">
          <div class="rules-head">${raw(icon(result.outcome === 'Approved' ? 'circle-check' : result.outcome === 'Rejected' ? 'circle-x' : 'triangle-alert', 18))}
            <b>${result.outcome === 'Approved' ? 'Will be approved automatically' : result.outcome === 'Rejected' ? 'Would be rejected' : 'Will go to a project admin for review'}</b>
            <span class="muted small right">${result.checks.filter((c) => c.ok).length} of ${result.checks.length} checks pass</span></div>
          ${result.checks.filter((c) => !c.ok).map((c) => html`<div class="rule ${c.severity}">${raw(icon(c.severity === 'reject' ? 'circle-x' : 'triangle-alert', 15))}<b>${c.code}</b><span>${c.message}</span></div>`)}
        </div>`);
      } catch { /* incomplete form - wait for more typing */ }
    }, 250);
    formModal({
      title: 'Book a delivery', wide: true, submitLabel: 'Book delivery', fields,
      onChange: (v, form) => {
        const a = look.find((x) => x.id === Number(v.activity_id));
        if (a && !form.elements.company.value) form.elements.company.value = a.responsible;
        check({ ...v, company: form.elements.company.value }, form);
      },
      onSubmit: async (v) => {
        const res = await api.post(`/api/projects/${pid}/deliveries`, v);
        toast(res.outcome === 'Approved' ? 'Delivery booked and approved' : res.outcome === 'Rejected' ? 'Saved as rejected - see the reasons on the card' : 'Booked - waiting for review', res.outcome === 'Approved' ? 'ok' : 'warn', 4200);
        day = v.delivery_date; setQuery({ date: day });
        await load(); draw();
      },
    });
  };

  page.addEventListener('click', (e) => {
    const s = e.target.closest('[data-shift]');
    if (s) { day = iso(addDays(day, Number(s.dataset.shift))); setQuery({ date: day }); draw(); return; }
    if (e.target.closest('[data-act=today]')) { day = todayIso(); setQuery({ date: null }); draw(); return; }
    const wd = e.target.closest('[data-day]');
    if (wd) { day = wd.dataset.day; setQuery({ date: day }); draw(); return; }
    const v = e.target.closest('[data-view]');
    if (v) { view = v.dataset.view; setPref('deliveries:view', view); page.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', b === v)); draw(); return; }
    const card = e.target.closest('.dv-card');
    if (card) { openItem(Number(card.dataset.id)); return; }
    const add = e.target.closest('[data-book]');
    if (add) { const [gate, time] = add.dataset.book.split('|'); book({ gate, time, date: day }); return; }
    if (e.target.closest('[data-act=new]')) book();
  });
  if (ctx.route.query.new && write) book();
}
