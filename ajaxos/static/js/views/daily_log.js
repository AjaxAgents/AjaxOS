// ============================================================================
// Daily Log: the superintendent's record of one day on site.
//
// ELI5: pick a day from the strip along the top (green = submitted, amber =
// draft, red = missing). Type in the weather, who was on site (manpower), and
// notes. Everything another tool already knows - which activities were in
// progress, which trucks arrived, which inspections happened - is filled in on
// the right automatically, so nobody types it twice. "Copy crews from previous
// day" saves re-typing the same companies every morning.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, dateFull, dow, html, iso, mount, parseDate, raw, todayIso } from '../core/dom.js';
import { setQuery } from '../core/router.js';
import { can } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { confirmDialog, toast } from '../ui/overlay.js';

const SKY = ['Sunny', 'Mostly sunny', 'Partly cloudy', 'Cloudy', 'Light rain', 'Scattered showers', 'Rain', 'Thunderstorms', 'Fog', 'Windy'];

/**
 * The Daily Log page: pick a day, see and edit its weather, manpower, notes and delays, with that day's deliveries,
 * inspections and scheduled work pulled in.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('daily_log', 'write');
  let day = ctx.route.query.date || todayIso();
  let calendar = [];
  let dirty = false;

  mount(ctx.main, html`<div class="page">
    <div data-slot="head"></div>
    <div class="dl-strip" data-slot="strip"></div>
    <div data-slot="body"></div></div>`);
  const page = ctx.main.querySelector('.page');

  const loadCalendar = async () => { calendar = await api.get(`/api/projects/${pid}/daily-logs?end=${todayIso()}`); };

  const drawStrip = () => {
    const end = parseDate(todayIso());
    const days = [];
    for (let i = 20; i >= 0; i--) days.push(addDays(end, -i));
    const byDate = Object.fromEntries(calendar.map((c) => [c.date, c]));
    mount(page.querySelector('[data-slot=strip]'), html`
      <button class="btn btn-icon btn-ghost" data-shift="-1" aria-label="Previous day">${raw(icon('chevron-left', 18))}</button>
      <div class="dl-days">${days.map((d) => {
        const k = iso(d);
        const c = byDate[k];
        const weekend = d.getDay() === 0 || d.getDay() === 6;
        const state = c ? (c.status === 'Submitted' ? 'ok' : 'draft') : weekend ? 'off' : k < todayIso() ? 'missing' : 'today';
        return html`<button class="dl-day ${k === day ? 'cur' : ''} ${state}" data-day="${k}" title="${c ? `${c.status}, ${c.workers} workers` : weekend ? 'Weekend' : 'No log'}">
          <small>${dow(d)}</small><b>${d.getDate()}</b><i></i></button>`;
      })}</div>
      <button class="btn btn-icon btn-ghost" data-shift="1" aria-label="Next day" ${day >= todayIso() ? 'disabled' : ''}>${raw(icon('chevron-right', 18))}</button>
      <input class="input" type="date" value="${day}" max="${todayIso()}" data-act="pick" style="width:150px" aria-label="Pick a date">`);
  };

  const drawBody = async () => {
    const d = await api.get(`/api/projects/${pid}/daily-logs/${day}`);
    if (!ctx.isCurrent()) return;
    const log = d.log || { notes: '', safety_notes: '', delays: '', status: 'Draft', weather: null };
    const w = log.weather || { am: 'Sunny', pm: 'Sunny', high: '', low: '', precip: 0, wind: '' };
    const editable = write;
    dirty = false;
    mount(page.querySelector('[data-slot=head]'), pageHead(ctx, {
      sub: html`${dateFull(day)}<span class="sep"></span>${d.log ? html`${statusPill(log.status, log.status === 'Submitted' ? 'ok' : 'warn')}<span style="margin-left:6px">${log.created_by ? `by ${log.created_by}` : ''}</span>` : 'No log yet for this day'}`,
      actions: html`
        <button class="btn" data-uc="Daily log photos" data-uc-source="procore">${raw(icon('camera', 16))}Photos</button>
        <button class="btn" data-uc="Daily log PDF export">${raw(icon('printer', 16))}PDF</button>
        ${editable ? html`<button class="btn" data-act="draft">${raw(icon('save', 16))}Save draft</button><button class="btn btn-primary" data-act="submit">${raw(icon('check', 16))}${log.status === 'Submitted' ? 'Update' : 'Submit'} log</button>` : ''}`,
    }));
    const dis = editable ? '' : 'disabled';
    const crewRow = (c = {}) => html`<tr>
      <td><input class="input input-sm" name="company" value="${c.company || ''}" list="dl-companies" ${dis} aria-label="Company"></td>
      <td><input class="input input-sm" name="trade" value="${c.trade || ''}" ${dis} aria-label="Trade"></td>
      <td class="num"><input class="input input-sm" type="number" min="0" name="workers" value="${c.workers ?? ''}" ${dis} style="width:70px;text-align:right" aria-label="Workers"></td>
      <td class="num"><input class="input input-sm" type="number" min="0" max="24" step="0.5" name="hours" value="${c.hours ?? 8}" ${dis} style="width:70px;text-align:right" aria-label="Hours"></td>
      <td><input class="input input-sm" name="location" value="${c.location || ''}" ${dis} aria-label="Location"></td>
      <td>${editable ? html`<button class="btn btn-ghost btn-icon btn-sm" data-act="rm" aria-label="Remove row">${raw(icon('trash-2', 15))}</button>` : ''}</td></tr>`;
    const companies = [...new Set(d.activities.map((a) => a.responsible))];

    mount(page.querySelector('[data-slot=body]'), html`<div class="split dl">
      <form class="col" style="gap:14px" data-form>
        <section class="panel"><div class="panel-head">${raw(icon('cloud-sun', 17))}<h3>Weather</h3></div><div class="panel-body form-grid" style="grid-template-columns:repeat(6,minmax(0,1fr))">
          <div class="field" style="grid-column:span 2"><label>Morning</label><select class="select" name="am" ${dis}>${SKY.map((s) => html`<option ${s === w.am ? 'selected' : ''}>${s}</option>`)}</select></div>
          <div class="field" style="grid-column:span 2"><label>Afternoon</label><select class="select" name="pm" ${dis}>${SKY.map((s) => html`<option ${s === w.pm ? 'selected' : ''}>${s}</option>`)}</select></div>
          <div class="field"><label>High °F</label><input class="input" type="number" name="high" value="${w.high}" ${dis}></div>
          <div class="field"><label>Low °F</label><input class="input" type="number" name="low" value="${w.low}" ${dis}></div>
          <div class="field" style="grid-column:span 2"><label>Rain (in)</label><input class="input" type="number" step="0.01" min="0" name="precip" value="${w.precip ?? 0}" ${dis}></div>
          <div class="field" style="grid-column:span 2"><label>Wind (mph)</label><input class="input" type="number" min="0" name="wind" value="${w.wind ?? ''}" ${dis}></div>
          <div class="field" style="grid-column:span 2;justify-content:flex-end"><button type="button" class="btn" data-uc="Automatic weather from the National Weather Service" data-uc-note="Fill weather from the jobsite's nearest station automatically.">${raw(icon('refresh-cw', 15))}Fill automatically</button></div>
        </div></section>

        <section class="panel"><div class="panel-head">${raw(icon('users-round', 17))}<h3>Manpower</h3><span class="muted small" data-slot="total"></span>
          ${editable ? html`<button type="button" class="btn btn-sm right" data-act="copy">${raw(icon('copy', 14))}Copy crews from previous day</button>` : ''}</div>
          <div class="dl-crew-wrap"><table class="dt dl-crew"><thead><tr><th>Company</th><th>Trade</th><th class="num">Workers</th><th class="num">Hours</th><th>Location</th><th></th></tr></thead>
          <tbody data-slot="crew">${(d.manpower.length ? d.manpower : editable ? [{}] : []).map(crewRow)}</tbody></table></div>
          <datalist id="dl-companies">${companies.map((c) => html`<option value="${c}">`)}</datalist>
          ${editable ? html`<div style="padding:10px 12px"><button type="button" class="btn btn-sm" data-act="add">${raw(icon('plus', 14))}Add company</button></div>` : ''}
        </section>

        <section class="panel"><div class="panel-head">${raw(icon('notebook-pen', 17))}<h3>Notes</h3></div><div class="panel-body col" style="gap:12px">
          <div class="field"><label>Work performed and general notes</label><textarea class="textarea" name="notes" rows="5" ${dis}>${log.notes}</textarea></div>
          <div class="form-grid"><div class="field"><label>Safety</label><textarea class="textarea" name="safety_notes" rows="3" ${dis}>${log.safety_notes}</textarea></div>
          <div class="field"><label>Delays and visitors</label><textarea class="textarea" name="delays" rows="3" ${dis}>${log.delays}</textarea></div></div>
        </div></section>
      </form>

      <aside class="col" style="gap:14px">
        <div class="callout"><span>${raw(icon('sparkles', 17))}</span><div class="small">These sections fill themselves from the Schedule, Deliveries and Inspections tools.</div></div>
        <section class="panel"><div class="panel-head">${raw(icon('chart-gantt', 17))}<h3>Work in progress</h3><span class="muted small right">${d.activities.length}</span></div>
          <div class="w-list">${d.activities.length ? d.activities.map((a) => html`<a class="w-row" href="#/p/${pid}/schedule?open=${a.id}"><div class="w-main"><b>${a.name}</b><small>${a.responsible}</small></div>
            <div class="w-side">${a.finished_today ? html`<span class="pill pill-ok">Finished</span>` : `${a.pct}%`}</div></a>`) : html`<div class="empty small">No scheduled work this day.</div>`}</div></section>
        <section class="panel"><div class="panel-head">${raw(icon('truck', 17))}<h3>Deliveries</h3><span class="muted small right">${d.deliveries.length}</span></div>
          <div class="w-list">${d.deliveries.length ? d.deliveries.map((x) => html`<div class="w-row"><span class="tag">${x.slot_start}</span><div class="w-main"><b>${x.material}</b><small>${x.company}, ${x.gate}</small></div>${statusPill(x.status)}</div>`) : html`<div class="empty small">No deliveries booked.</div>`}</div></section>
        <section class="panel"><div class="panel-head">${raw(icon('clipboard-check', 17))}<h3>Inspections</h3><span class="muted small right">${d.inspections.length}</span></div>
          <div class="w-list">${d.inspections.length ? d.inspections.map((x) => html`<div class="w-row"><div class="w-main"><b>${x.inspection_type}</b><small>${x.inspector || x.location}</small></div>${statusPill(x.status)}</div>`) : html`<div class="empty small">No inspections.</div>`}</div></section>
      </aside></div>`);

    const form = page.querySelector('[data-form]');
    const crew = page.querySelector('[data-slot=crew]');
    const total = () => {
      const rows = [...crew.querySelectorAll('tr')];
      const workers = rows.reduce((t, r) => t + (Number(r.querySelector('[name=workers]').value) || 0), 0);
      const hours = rows.reduce((t, r) => t + (Number(r.querySelector('[name=workers]').value) || 0) * (Number(r.querySelector('[name=hours]').value) || 0), 0);
      page.querySelector('[data-slot=total]').textContent = `${workers} workers, ${hours.toLocaleString()} man-hours`;
    };
    total();
    form.addEventListener('input', () => { dirty = true; total(); });
    form.addEventListener('submit', (e) => e.preventDefault());

    const collect = (status) => ({
      status,
      weather: { am: form.am.value, pm: form.pm.value, high: Number(form.high.value) || null, low: Number(form.low.value) || null,
        precip: Number(form.precip.value) || 0, wind: Number(form.wind.value) || null },
      notes: form.notes.value, safety_notes: form.safety_notes.value, delays: form.delays.value,
      manpower: [...crew.querySelectorAll('tr')].map((r) => ({
        company: r.querySelector('[name=company]').value.trim(), trade: r.querySelector('[name=trade]').value.trim(),
        workers: Number(r.querySelector('[name=workers]').value) || 0, hours: Number(r.querySelector('[name=hours]').value) || 0,
        location: r.querySelector('[name=location]').value.trim(),
      })).filter((c) => c.company),
    });
    const save = async (status) => {
      try {
        await api.put(`/api/projects/${pid}/daily-logs/${day}`, collect(status));
        toast(status === 'Submitted' ? `Daily log for ${dateFull(day)} submitted` : 'Draft saved', 'ok');
        await loadCalendar(); drawStrip(); await drawBody();
      } catch (err) { toast(err.message, 'crit'); }
    };
    page.querySelector('[data-act=draft]')?.addEventListener('click', () => save('Draft'));
    page.querySelector('[data-act=submit]')?.addEventListener('click', () => save('Submitted'));
    page.querySelector('[data-act=add]')?.addEventListener('click', () => { crew.insertAdjacentHTML('beforeend', String(crewRow())); crew.lastElementChild.querySelector('input').focus(); });
    crew.addEventListener('click', (e) => { if (e.target.closest('[data-act=rm]')) { e.target.closest('tr').remove(); dirty = true; total(); } });
    page.querySelector('[data-act=copy]')?.addEventListener('click', async () => {
      const prev = [...calendar].reverse().find((c) => c.date < day);
      if (!prev) { toast('No earlier log to copy from.', 'warn'); return; }
      const p = await api.get(`/api/projects/${pid}/daily-logs/${prev.date}`);
      crew.innerHTML = String(html`${p.manpower.map(crewRow)}`);
      dirty = true; total();
      toast(`Copied ${p.manpower.length} crews from ${dateFull(prev.date)}`, 'ok');
    });
  };

  const go = async (k) => {
    if (dirty && write && !(await confirmDialog({ title: 'Leave without saving?', message: 'You have changes on this log that are not saved.', confirm: 'Leave', danger: true }))) return;
    day = k; setQuery({ date: k }); drawStrip(); drawBody();
  };
  page.querySelector('[data-slot=strip]').addEventListener('click', (e) => {
    const b = e.target.closest('[data-day]');
    if (b) go(b.dataset.day);
    const s = e.target.closest('[data-shift]');
    if (s) { const k = iso(addDays(day, Number(s.dataset.shift))); if (k <= todayIso()) go(k); }
  });
  page.querySelector('[data-slot=strip]').addEventListener('change', (e) => { if (e.target.dataset.act === 'pick' && e.target.value) go(e.target.value); });

  await loadCalendar();
  if (!ctx.isCurrent()) return;
  drawStrip();
  await drawBody();
  // Keep the strip scrolled so the chosen day is visible.
  // (Scroll only the strip itself - scrollIntoView would also nudge the whole page sideways on phones.)
  const strip = page.querySelector('.dl-days'), cur = page.querySelector('.dl-day.cur');
  if (strip && cur) strip.scrollLeft = cur.offsetLeft - strip.offsetLeft - strip.clientWidth / 2 + cur.offsetWidth / 2;
}
