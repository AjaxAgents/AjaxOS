// ============================================================================
// Look-Ahead: the next 3 or 6 weeks of work, day by day - the sheet a
// superintendent walks the foremen through every week.
//
// ELI5: rows are activities happening soon, grouped by company (or by area);
// columns are working days. A shaded square means "that crew should be working
// on this that day" according to the live schedule. Red squares are critical.
// Superintendents and schedulers can type a new % complete right in the row -
// it saves immediately and the whole schedule is recalculated.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, dateLong, dow, esc, html, iso, mount, parseDate, raw, todayIso } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { getPref, setPref } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { printPage, toast } from '../ui/overlay.js';

/**
 * The Look-Ahead page: the activities starting or running in the next 3 or 6 weeks, by week and trade, from the live
 * schedule.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  let data = await api.get(`/api/projects/${pid}/schedule`);
  if (!ctx.isCurrent()) return;
  let weeks = getPref('lookahead:weeks', 3);
  let groupBy = getPref('lookahead:group', 'responsible');

  mount(ctx.main, html`<div class="page full">
    ${pageHead(ctx, { sub: html`Built live from the schedule. Data date ${dateLong(data.data_date)}.`, actions: html`
      <button class="btn" data-uc="Email look-ahead to subcontractors">${raw(icon('send', 16))}Send to subs</button>
      <button class="btn" data-act="print">${raw(icon('printer', 16))}Print</button>` })}
    <div class="toolbar">
      <div class="btn-group" role="group" aria-label="Window">
        <button class="btn" data-weeks="3" aria-pressed="${weeks === 3}">3 weeks</button><button class="btn" data-weeks="6" aria-pressed="${weeks === 6}">6 weeks</button></div>
      <select class="select" data-act="group" style="width:auto"><option value="responsible">Group by company</option><option value="wbs">Group by area</option></select>
      <span class="right small muted row" style="gap:12px"><span class="row" style="gap:5px"><i class="la-key"></i>Scheduled</span><span class="row" style="gap:5px"><i class="la-key crit"></i>Critical</span><span class="row" style="gap:5px"><i class="la-key done"></i>Worked</span></span>
    </div>
    <div class="panel" style="overflow:auto" data-slot="grid"></div>
  </div>`);
  const page = ctx.main.querySelector('.page');
  page.querySelector('[data-act=group]').value = groupBy;

  const draw = () => {
    // Working days in the window, starting this Monday.
    const today = parseDate(todayIso());
    const monday = addDays(today, -((today.getDay() + 6) % 7));
    const days = [];
    for (let d = monday; days.length < weeks * 5; d = addDays(d, 1)) if (d.getDay() > 0 && d.getDay() < 6) days.push(d);
    const end = days.at(-1);
    const acts = data.activities.filter((a) => !a.is_milestone && !a.actual_finish && a.early_start
      && parseDate(a.actual_start || a.early_start) <= end && parseDate(a.early_finish) >= monday);
    const groups = new Map();
    acts.forEach((a) => { const k = a[groupBy] || '—'; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(a); });
    const canEdit = data.can_edit;
    const t = iso(today);
    mount(page.querySelector('[data-slot=grid]'), html`<table class="la">
      <thead><tr><th class="la-name">Activity</th><th class="num">Float</th><th class="num">Done</th>
        ${days.map((d, i) => html`<th class="la-day ${iso(d) === t ? 'today' : ''} ${i % 5 === 0 ? 'wk' : ''}"><small>${dow(d)}</small>${d.getDate()}</th>`)}</tr></thead>
      <tbody>${[...groups.entries()].map(([g, list]) => html`
        <tr class="la-group"><td colspan="${days.length + 3}">${g} <span class="muted">(${list.length})</span></td></tr>
        ${list.map((a) => {
          const s = parseDate(a.actual_start || a.early_start), f = parseDate(a.early_finish);
          return html`<tr data-id="${a.id}"><td class="la-name"><a href="${projectLink(pid, 'schedule', { open: a.id })}"><span class="muted">${a.code}</span> ${a.name}</a>
              <div class="small muted">${groupBy === 'wbs' ? a.responsible : a.wbs}</div></td>
            <td class="num ${a.total_float < 0 ? 't-crit strong' : ''}">${a.total_float ?? ''}</td>
            <td class="num">${canEdit ? html`<input class="input input-sm la-pct" type="number" min="0" max="100" step="5" value="${a.pct_complete}" data-pct="${a.id}" aria-label="Percent complete">` : `${a.pct_complete}%`}</td>
            ${days.map((d, i) => {
              const on = d >= s && d <= f;
              const past = d < today;
              return html`<td class="la-cell ${iso(d) === t ? 'today' : ''} ${i % 5 === 0 ? 'wk' : ''}">${on ? html`<span class="la-on ${a.is_critical ? 'crit' : ''} ${past ? 'done' : ''}"></span>` : ''}</td>`;
            })}</tr>`;
        })}`)}
      ${acts.length ? '' : html`<tr><td colspan="${days.length + 3}"><div class="empty">Nothing scheduled in this window.</div></td></tr>`}</tbody></table>`);
  };
  draw();

  page.addEventListener('click', (e) => {
    const w = e.target.closest('[data-weeks]');
    if (w) { weeks = Number(w.dataset.weeks); setPref('lookahead:weeks', weeks); page.querySelectorAll('[data-weeks]').forEach((b) => b.setAttribute('aria-pressed', b === w)); draw(); }
    if (e.target.closest('[data-act=print]')) printPage();
  });
  page.querySelector('[data-act=group]').addEventListener('change', (e) => { groupBy = e.target.value; setPref('lookahead:group', groupBy); draw(); });
  page.addEventListener('change', async (e) => {
    const input = e.target.closest('[data-pct]');
    if (!input) return;
    try {
      const before = data.summary.forecast_finish;
      await api.patch(`/api/projects/${pid}/activities/${input.dataset.pct}`, { pct_complete: Number(input.value) });
      data = await api.get(`/api/projects/${pid}/schedule`);
      const name = data.activities.find((a) => a.id === Number(input.dataset.pct))?.name;
      toast(`${esc(name)} saved at ${input.value}%. ${before !== data.summary.forecast_finish ? `Forecast finish is now ${dateLong(data.summary.forecast_finish)}.` : 'Forecast finish unchanged.'}`, 'ok', 4200);
      draw();
    } catch (err) { toast(err.message, 'crit'); }
  });
}
