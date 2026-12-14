// ============================================================================
// Schedule: a fast Gantt chart of the CPM schedule (P6 / Outbuild).
//
// ELI5: each row is an activity; its bar runs from start to finish on the
// calendar along the top. Red bars are on the CRITICAL PATH (zero or negative
// float - if they slip, the job slips). The darker part of a bar is the work
// already done. Thin grey bars underneath are the original plan (baseline). Lines
// between bars are the logic ("this can't start until that finishes").
//
// Click a row to see everything about that activity - including the submittals,
// RFIs, inspections and deliveries tied to it - and, if your role allows,
// update its progress. The server re-runs the CPM math immediately, so every
// date downstream is correct a moment later.
//
// How it's drawn: one scrolling box. The left columns stick to the left edge,
// the timeline header sticks to the top, and bars are absolutely positioned by
// date x pixels-per-day. Logic lines are one SVG layer on top.
// ============================================================================

import { api } from '../core/api.js';
import { addDays, date, dateLong, dateP6, html, mount, parseDate, pct, raw, todayIso } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { can, getPref, setPref } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { openDrawer, toast } from '../ui/overlay.js';

const ZOOM = { week: 22, month: 6, quarter: 2.2 }; // pixels per calendar day
const ROW = 30;
const FILTERS = [['all', 'All'], ['critical', 'Critical'], ['progress', 'In progress'], ['3wk', 'Next 3 weeks'], ['6wk', 'Next 6 weeks']];

/**
 * The Schedule page: a fast Gantt of the P6/Outbuild schedule with the critical path, float, filters, zoom, progress
 * updates and the CPM recalculate button.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  let data = await api.get(`/api/projects/${pid}/schedule`);
  if (!ctx.isCurrent()) return;
  const opts = { zoom: 'month', filter: 'all', baseline: true, links: false, collapsed: [], q: '', ...getPref('schedule:view', {}) };
  const saveOpts = () => setPref('schedule:view', { zoom: opts.zoom, filter: opts.filter, baseline: opts.baseline, links: opts.links, collapsed: opts.collapsed });
  let related = null; // submittals/RFIs/etc. loaded the first time a drawer opens

  const head = () => {
    const s = data.summary;
    return pageHead(ctx, {
      sub: html`Data date ${dateLong(data.data_date)}<span class="sep"></span>${data.activities.length} activities<span class="sep"></span>Forecast finish ${dateLong(s.forecast_finish)}
        <span class="${s.variance_days > 0 ? 't-crit' : 't-ok'}" style="margin-left:6px">${s.variance_days > 0 ? `${s.variance_days} working days past contract` : 'meets contract date'}</span>`,
      actions: html`
        <button class="btn" data-uc="Sync from Primavera P6" data-uc-source="p6">${raw(icon('refresh-cw', 16))}Sync from P6</button>
        ${can('schedule', 'write') ? html`<button class="btn" data-act="recalc">${raw(icon('activity', 16))}Recalculate</button>` : ''}
        <button class="btn" data-uc="Export schedule (XER / PDF)">${raw(icon('download', 16))}Export</button>`,
    });
  };

  mount(ctx.main, html`<div class="page full">
    <div data-slot="head">${head()}</div>
    <div class="toolbar">
      <div class="search-box" style="width:200px">${raw(icon('search', 15))}<input class="input" type="search" placeholder="Find activity or ID" data-act="q"></div>
      <div class="btn-group" role="group" aria-label="Filter">${FILTERS.map(([k, l]) => html`<button class="btn" data-filter="${k}" aria-pressed="${opts.filter === k}">${l}</button>`)}</div>
      <div class="btn-group" role="group" aria-label="Zoom" style="margin-left:auto">${Object.keys(ZOOM).map((z) => html`<button class="btn" data-zoom="${z}" aria-pressed="${opts.zoom === z}">${z[0].toUpperCase() + z.slice(1)}</button>`)}</div>
      <label class="row small" style="gap:6px;cursor:pointer"><input type="checkbox" data-act="baseline" ${opts.baseline ? 'checked' : ''}>Baseline</label>
      <label class="row small" style="gap:6px;cursor:pointer"><input type="checkbox" data-act="links" ${opts.links ? 'checked' : ''}>Logic lines</label>
      <div class="btn-group"><button class="btn btn-icon" data-act="expand" data-tip="Expand all groups" aria-label="Expand all">${raw(icon('chevron-down', 16))}</button>
        <button class="btn btn-icon" data-act="collapse" data-tip="Collapse all groups" aria-label="Collapse all">${raw(icon('chevron-up', 16))}</button></div>
    </div>
    <div data-slot="stats" class="sched-stats"></div>
    <div class="gantt" data-slot="gantt" tabindex="0" aria-label="Gantt chart"></div>
    <div class="g-legend small muted">
      <span><i class="lg-bar"></i>Has float</span><span><i class="lg-bar crit"></i>Critical path</span><span><i class="lg-bar done"></i>Complete</span>
      <span><i class="lg-bar base"></i>Baseline</span><span><i class="lg-ms"></i>Milestone</span><span><i class="lg-line"></i>Data date</span><span><i class="lg-line contract"></i>Contract completion</span>
    </div>
  </div>`);

  const page = ctx.main.querySelector('.page');
  const gantt = page.querySelector('[data-slot=gantt]');

  // ------------------------------------------------------------------ which rows to show
  const visible = () => {
    const today = parseDate(todayIso());
    const horizon = opts.filter === '3wk' ? 21 : 42;
    const q = opts.q.toLowerCase();
    return data.activities.filter((a) => {
      if (q && !`${a.code} ${a.name} ${a.responsible}`.toLowerCase().includes(q)) return false;
      if (opts.filter === 'critical') return a.is_critical && !a.actual_finish;
      if (opts.filter === 'progress') return a.actual_start && !a.actual_finish;
      if (opts.filter === '3wk' || opts.filter === '6wk') {
        const s = parseDate(a.actual_start || a.early_start);
        return !a.actual_finish && s <= addDays(today, horizon);
      }
      return true;
    });
  };

  const drawStats = () => {
    const s = data.summary;
    mount(page.querySelector('[data-slot=stats]'), html`
      <div class="sstat"><b>${pct(s.pct_complete, 1)}</b><span>complete (plan ${pct(s.planned_pct, 1)})</span></div>
      <div class="sstat"><b class="${s.critical_count ? 't-crit' : ''}">${s.critical_count}</b><span>critical activities open</span></div>
      <div class="sstat"><b class="${s.negative_float_count ? 't-crit' : ''}">${s.negative_float_count}</b><span>with negative float (worst ${s.worst_float}d)</span></div>
      <div class="sstat"><b>${s.open_ends ?? '—'}</b><span>open ends</span></div>
      <div class="sstat"><b>${s.out_of_sequence ?? '—'}</b><span>out of sequence</span></div>`);
  };

  // ------------------------------------------------------------------ the chart
  const drawGantt = () => {
    const acts = visible();
    const ppd = ZOOM[opts.zoom];
    const allDates = data.activities.flatMap((a) => [a.baseline_start, a.early_start, a.actual_start, a.early_finish, a.baseline_finish]).filter(Boolean).map(parseDate);
    let start = new Date(Math.min(...allDates)); start = addDays(start, -10 - ((start.getDay() + 6) % 7)); // a Monday before the first date
    const end = addDays(new Date(Math.max(...allDates, parseDate(data.contract_completion))), 30);
    const days = Math.round((end - start) / 86400000);
    const W = days * ppd;
    const X = (d) => (d ? Math.round(((parseDate(d) - start) / 86400000) * ppd) : 0);
    const XE = (d) => X(d) + ppd; // the END of a day (finish dates are inclusive)

    // Group rows by WBS, keeping the schedule's own order.
    const groups = [];
    acts.forEach((a) => {
      let g = groups.find((x) => x.wbs === a.wbs);
      if (!g) { g = { wbs: a.wbs, items: [] }; groups.push(g); }
      g.items.push(a);
    });

    // Timeline header: months (and quarters) on top, weeks or months below.
    const top = [], bottom = [];
    for (let d = new Date(start); d < end;) {
      const next = new Date(d.getFullYear(), d.getMonth() + 1, 1);
      const label = opts.zoom === 'quarter' ? (d.getMonth() % 3 === 0 || d.getTime() === start.getTime() ? `Q${Math.floor(d.getMonth() / 3) + 1} ${d.getFullYear()}` : '') : d.toLocaleString('en-US', { month: 'long', year: 'numeric' });
      top.push(html`<div class="g-cell" style="left:${X(d)}px;width:${X(next) - X(d)}px">${label}</div>`);
      if (opts.zoom === 'quarter') bottom.push(html`<div class="g-cell" style="left:${X(d)}px;width:${X(next) - X(d)}px">${d.toLocaleString('en-US', { month: 'short' })}</div>`);
      d = next;
    }
    if (opts.zoom !== 'quarter') {
      for (let d = new Date(start); d < end; d = addDays(d, 7)) {
        bottom.push(html`<div class="g-cell" style="left:${X(d)}px;width:${7 * ppd}px">${opts.zoom === 'week' ? date(d) : d.getDate()}</div>`);
      }
    }

    let y = 0;
    const rowsHtml = [];
    const pos = {}; // activity id -> {y, x1, x2}
    groups.forEach((g) => {
      const closed = opts.collapsed.includes(g.wbs);
      const gs = g.items.map((a) => a.actual_start || a.early_start).filter(Boolean).sort()[0];
      const gf = g.items.map((a) => a.actual_finish || a.early_finish).filter(Boolean).sort().at(-1);
      const gpct = g.items.reduce((t, a) => t + a.duration_days * a.pct_complete, 0) / Math.max(g.items.reduce((t, a) => t + a.duration_days, 0), 1);
      rowsHtml.push(html`<div class="g-row g-group" data-wbs="${g.wbs}">
        <div class="g-left"><button class="g-twist" aria-label="${closed ? 'Expand' : 'Collapse'} ${g.wbs}">${raw(icon(closed ? 'chevron-right' : 'chevron-down', 14))}</button>
          <span class="g-name">${g.wbs || 'Ungrouped'} <span class="muted">(${g.items.length})</span></span><span class="g-c">${dateP6(gs)}</span><span class="g-c">${dateP6(gf)}</span><span class="g-c g-n"></span><span class="g-c g-n">${pct(gpct)}</span></div>
        <div class="g-track" style="width:${W}px"><span class="g-sum" style="left:${X(gs)}px;width:${Math.max(XE(gf) - X(gs), 2)}px"></span></div></div>`);
      y += ROW;
      if (closed) return;
      g.items.forEach((a) => {
        const s = a.actual_start || a.early_start, f = a.actual_finish || a.early_finish;
        const done = !!a.actual_finish;
        const cls = done ? 'done' : a.is_critical ? 'crit' : '';
        const x1 = X(s), x2 = a.is_milestone ? X(s) : XE(f);
        pos[a.id] = { y: y + ROW / 2, x1, x2 };
        const bar = a.is_milestone
          ? html`<span class="g-ms ${cls}" style="left:${x1 - 6}px" title="${a.name}: ${dateLong(s)}"></span>`
          : html`<span class="g-bar ${cls}" style="left:${x1}px;width:${Math.max(x2 - x1, 3)}px" title="${a.code} ${a.name}: ${dateLong(s)} – ${dateLong(f)}">
              ${!done && a.pct_complete > 0 ? html`<span class="g-prog" style="width:${a.pct_complete}%"></span>` : ''}</span>`;
        const base = opts.baseline && a.baseline_start
          ? html`<span class="g-base" style="left:${X(a.baseline_start)}px;width:${Math.max(XE(a.baseline_finish) - X(a.baseline_start), 3)}px"></span>` : '';
        const label = opts.zoom !== 'quarter' && !a.is_milestone ? html`<span class="g-label" style="left:${x2 + 8}px">${a.responsible}</span>` : '';
        const tf = a.total_float;
        rowsHtml.push(html`<div class="g-row ${a.id === Number(ctx.route.query.open) ? 'sel' : ''}" data-id="${a.id}">
          <div class="g-left"><span class="g-code">${a.code}</span><span class="g-name" title="${a.name}">${a.name}</span>
            <span class="g-c">${dateP6(s)}</span><span class="g-c">${dateP6(f)}</span>
            <span class="g-c g-n ${tf !== null && tf < 0 ? 't-crit strong' : ''}">${tf ?? ''}</span><span class="g-c g-n">${pct(a.pct_complete)}</span></div>
          <div class="g-track" style="width:${W}px">${base}${bar}${label}</div></div>`);
        y += ROW;
      });
    });

    // Logic lines (finish-to-start drawn as a small elbow from the end of one bar to the start of the next).
    let svg = '';
    if (opts.links) {
      const paths = data.links.filter((l) => pos[l.pred] && pos[l.succ]).map((l) => {
        const a = pos[l.pred], b = pos[l.succ];
        const sx = l.kind === 'SS' ? a.x1 : a.x2, ex = l.kind === 'FF' ? b.x2 : b.x1;
        const midX = Math.max(sx + 6, Math.min(ex - 6, sx + 10));
        return `<path d="M${sx},${a.y} H${midX} V${b.y} H${ex - 2}" /><path class="arrow" d="M${ex - 6},${b.y - 3} L${ex - 1},${b.y} L${ex - 6},${b.y + 3}"/>`;
      });
      svg = `<svg class="g-links" width="${W}" height="${y}">${paths.join('')}</svg>`;
    }
    const weekend = opts.zoom === 'week' ? `--wk-off:${-X(start)}px;` : '';
    mount(gantt, html`<div class="g-inner" style="--W:${W}px;--ppd:${ppd}px;${weekend}">
      <div class="g-head">
        <div class="g-left g-lhead"><span class="g-code">ID</span><span class="g-name">Activity</span><span class="g-c">Start</span><span class="g-c">Finish</span><span class="g-c g-n" title="Total float, working days">Float</span><span class="g-c g-n">Done</span></div>
        <div class="g-scale" style="width:${W}px"><div class="g-scale-top">${top}</div><div class="g-scale-bot">${bottom}</div></div>
      </div>
      <div class="g-body ${opts.zoom === 'week' ? 'weekends' : ''}">
        ${rowsHtml.length ? rowsHtml : html`<div class="empty">No activities match.</div>`}
        <div class="g-overlay" style="height:${y}px">
          ${raw(svg)}
          <span class="g-today" style="left:${X(data.data_date)}px" title="Data date ${dateLong(data.data_date)}"></span>
          ${data.contract_completion ? html`<span class="g-contract" style="left:${XE(data.contract_completion)}px" title="Contract completion ${dateLong(data.contract_completion)}"></span>` : ''}
        </div>
      </div></div>`);
    return { X };
  };

  let scale = drawGantt();
  drawStats();
  const scrollToToday = () => {
    const left = page.querySelector('.g-left')?.offsetWidth || 0;
    gantt.scrollLeft = Math.max(0, scale.X(data.data_date) - (gantt.clientWidth - left) * 0.3);
  };
  scrollToToday();

  // ------------------------------------------------------------------ details drawer
  const openActivity = async (id) => {
    const a = data.activities.find((x) => x.id === id);
    if (!a) return;
    setQuery({ open: id });
    gantt.querySelectorAll('.g-row.sel').forEach((r) => r.classList.remove('sel'));
    gantt.querySelector(`.g-row[data-id="${id}"]`)?.classList.add('sel');
    const name = (aid) => data.activities.find((x) => x.id === aid);
    const preds = data.links.filter((l) => l.succ === id).map((l) => ({ ...l, act: name(l.pred) }));
    const succs = data.links.filter((l) => l.pred === id).map((l) => ({ ...l, act: name(l.succ) }));
    const status = a.actual_finish ? 'Complete' : a.actual_start ? 'In progress' : 'Not started';
    const rel = (list) => list.length ? html`<div class="w-list" style="border:1px solid var(--line-soft);border-radius:var(--r)">${list.map((l) => html`<button class="w-row" style="width:100%;border:0;border-bottom:1px solid var(--line-soft);background:none;text-align:left;cursor:pointer" data-goto="${l.act.id}">
        <span class="tag">${l.kind}${l.lag ? ` +${l.lag}` : ''}</span><div class="w-main"><b>${l.act.code} ${l.act.name}</b><small>${date(l.act.actual_start || l.act.early_start)} – ${date(l.act.actual_finish || l.act.early_finish)}</small></div>
        ${l.act.is_critical && !l.act.actual_finish ? html`<span class="pill pill-crit">Critical</span>` : ''}</button>`)}</div>` : html`<div class="muted small">None</div>`;

    const dr = openDrawer({
      title: a.name, wide: true,
      sub: html`<span class="tag tag-ajax">${a.code}</span><span>${a.wbs}</span>${statusPill(status)}${a.is_critical && !a.actual_finish ? html`<span class="pill pill-crit">Critical path</span>` : ''}`,
      onClose: () => { setQuery({ open: null }); gantt.querySelectorAll('.g-row.sel').forEach((r) => r.classList.remove('sel')); },
      body: html`
        <dl class="facts">
          <dt>Responsible</dt><dd>${a.responsible || '—'}</dd>
          <dt>Duration</dt><dd>${a.duration_days} working days${a.actual_start && !a.actual_finish ? `, ${a.remaining_days} remaining` : ''}</dd>
          <dt>Total float</dt><dd class="${a.total_float < 0 ? 't-crit strong' : ''}">${a.total_float === null ? '—' : `${a.total_float} working days`}</dd>
        </dl>
        <div><div class="section-title">Dates</div>
          <table class="dt" style="border:1px solid var(--line-soft);border-radius:var(--r)"><thead><tr><th></th><th>Start</th><th>Finish</th></tr></thead><tbody style="cursor:default">
            <tr><td>Baseline</td><td>${dateLong(a.baseline_start)}</td><td>${dateLong(a.baseline_finish)}</td></tr>
            <tr><td>Forecast (early)</td><td>${dateLong(a.early_start)}</td><td>${dateLong(a.early_finish)}</td></tr>
            <tr><td>Latest allowed</td><td>${dateLong(a.late_start)}</td><td>${dateLong(a.late_finish)}</td></tr>
            <tr><td>Actual</td><td>${dateLong(a.actual_start)}</td><td>${dateLong(a.actual_finish)}</td></tr></tbody></table></div>
        ${data.can_edit && !a.is_milestone ? html`<form class="panel" data-progress style="padding:14px"><div class="section-title">${raw(icon('pencil', 16))}Update progress</div>
          <div class="row" style="gap:12px"><input type="range" min="0" max="100" step="5" value="${a.pct_complete}" class="grow" name="pct_range">
            <input class="input" type="number" min="0" max="100" name="pct" value="${a.pct_complete}" style="width:84px"><span class="muted">%</span></div>
          <div class="form-grid" style="margin-top:12px">
            <div class="field"><label>Actual start</label><input class="input" type="date" name="actual_start" value="${a.actual_start || ''}"></div>
            <div class="field"><label>Actual finish</label><input class="input" type="date" name="actual_finish" value="${a.actual_finish || ''}"></div></div>
          <div class="row" style="margin-top:12px"><span class="small muted grow">Saving re-runs the critical path for the whole schedule.</span><button class="btn btn-primary" type="submit">Save progress</button></div></form>` : ''}
        <div><div class="section-title">Predecessors <span class="muted small">(must happen first)</span></div>${rel(preds)}</div>
        <div><div class="section-title">Successors <span class="muted small">(waiting on this)</span></div>${rel(succs)}</div>
        <div data-slot="related"><div class="section-title">Linked items</div><div class="row muted small"><div class="spinner"></div>Loading linked submittals, RFIs and inspections…</div></div>`,
    });

    dr.body.addEventListener('click', (e) => { const g = e.target.closest('[data-goto]'); if (g) openActivity(Number(g.dataset.goto)); });
    const form = dr.body.querySelector('[data-progress]');
    if (form) {
      form.pct_range.addEventListener('input', () => { form.pct.value = form.pct_range.value; });
      form.pct.addEventListener('input', () => { form.pct_range.value = form.pct.value; });
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const body = { pct_complete: Number(form.pct.value) };
        if (form.actual_start.value) body.actual_start = form.actual_start.value;
        if (form.actual_finish.value) body.actual_finish = form.actual_finish.value;
        try {
          await api.patch(`/api/projects/${pid}/activities/${id}`, body);
          const before = data.summary.forecast_finish;
          data = await api.get(`/api/projects/${pid}/schedule`);
          mount(page.querySelector('[data-slot=head]'), head());
          scale = drawGantt(); drawStats();
          toast(before === data.summary.forecast_finish ? `Saved. Forecast finish unchanged (${date(before)}).` : `Saved. Forecast finish moved from ${date(before)} to ${date(data.summary.forecast_finish)}.`, 'ok', 4500);
          openActivity(id);
        } catch (err) { toast(err.message, 'crit'); }
      });
    }

    // Cross-references: everything in other tools that points at this activity.
    if (!related) {
      const get = (tool, url, pick) => (can(tool) ? api.get(url).then(pick).catch(() => []) : Promise.resolve([]));
      const [subs, rfis, ins, dels] = await Promise.all([
        get('submittals', `/api/projects/${pid}/submittals`, (x) => x), get('rfis', `/api/projects/${pid}/rfis`, (x) => x),
        get('inspections', `/api/projects/${pid}/inspections`, (x) => x.inspections), get('deliveries', `/api/projects/${pid}/deliveries`, (x) => x.deliveries),
      ]);
      related = { subs, rfis, ins, dels };
    }
    const slot = dr.body.querySelector('[data-slot=related]');
    if (!slot) return;
    const mine = (list) => list.filter((x) => x.activity_id === id);
    const items = [
      ...mine(related.subs).map((s) => ({ ic: 'file-check', title: `${s.number} ${s.title}`, sub: s.at_risk ? `At risk: lands ${s.risk.days_short} days late` : s.status, href: projectLink(pid, 'submittals', { open: s.id }), crit: s.at_risk })),
      ...mine(related.rfis).map((r) => ({ ic: 'message-circle-question', title: `RFI ${String(r.number).padStart(3, '0')} ${r.subject}`, sub: r.status, href: projectLink(pid, 'rfis', { open: r.id }) })),
      ...mine(related.ins).map((i) => ({ ic: 'clipboard-check', title: i.inspection_type, sub: `${i.status} ${i.scheduled_date ? date(i.scheduled_date) : ''}`, href: projectLink(pid, 'inspections') })),
      ...mine(related.dels).map((d) => ({ ic: 'truck', title: `${d.material} (${d.company})`, sub: `${d.status} ${date(d.delivery_date)} ${d.slot_start}`, href: projectLink(pid, 'deliveries', { date: d.delivery_date }) })),
    ];
    mount(slot, html`<div class="section-title">Linked items <span class="muted small">(from other tools)</span></div>
      ${items.length ? html`<div class="w-list" style="border:1px solid var(--line-soft);border-radius:var(--r)">${items.map((it) => html`<a class="w-row" href="${it.href}">${raw(icon(it.ic, 16))}
        <div class="w-main"><b>${it.title}</b><small class="${it.crit ? 't-crit' : ''}">${it.sub}</small></div>${raw(icon('chevron-right', 14))}</a>`)}</div>` : html`<div class="muted small">Nothing in Submittals, RFIs, Inspections or Deliveries points at this activity.</div>`}`);
  };

  // ------------------------------------------------------------------ interactions
  page.addEventListener('click', async (e) => {
    const f = e.target.closest('[data-filter]');
    if (f) { opts.filter = f.dataset.filter; page.querySelectorAll('[data-filter]').forEach((b) => b.setAttribute('aria-pressed', b === f)); saveOpts(); scale = drawGantt(); return; }
    const z = e.target.closest('[data-zoom]');
    if (z) { opts.zoom = z.dataset.zoom; page.querySelectorAll('[data-zoom]').forEach((b) => b.setAttribute('aria-pressed', b === z)); saveOpts(); scale = drawGantt(); scrollToToday(); return; }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'expand') { opts.collapsed = []; saveOpts(); scale = drawGantt(); return; }
    if (act === 'collapse') { opts.collapsed = [...new Set(data.activities.map((a) => a.wbs))]; saveOpts(); scale = drawGantt(); return; }
    if (act === 'recalc') {
      try {
        const r = await api.post(`/api/projects/${pid}/schedule/recalculate`);
        data = await api.get(`/api/projects/${pid}/schedule`);
        scale = drawGantt(); drawStats();
        toast(`Recalculated. Forecast finish ${date(r.finish)}; ${r.open_starts + r.open_finishes} open ends; ${r.out_of_sequence} out of sequence.`, 'ok', 5000);
      } catch (err) { toast(err.message, 'crit'); }
      return;
    }
    const twist = e.target.closest('.g-group');
    if (twist) {
      const w = twist.dataset.wbs;
      opts.collapsed = opts.collapsed.includes(w) ? opts.collapsed.filter((x) => x !== w) : [...opts.collapsed, w];
      saveOpts(); scale = drawGantt();
      return;
    }
    const row = e.target.closest('.g-row[data-id]');
    if (row) openActivity(Number(row.dataset.id));
  });
  page.addEventListener('change', (e) => {
    const act = e.target.dataset.act;
    if (act === 'baseline' || act === 'links') { opts[act] = e.target.checked; saveOpts(); scale = drawGantt(); }
  });
  page.querySelector('[data-act=q]').addEventListener('input', (e) => { opts.q = e.target.value.trim(); scale = drawGantt(); });

  if (ctx.route.query.open) openActivity(Number(ctx.route.query.open));
}
