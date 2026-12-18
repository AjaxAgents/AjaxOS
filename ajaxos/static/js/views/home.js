// ============================================================================
// Project Home: a dashboard of "widgets" each person arranges for themselves.
//
// ELI5: the top banner says which job you're on and how it's doing. Below it are
// widgets - small cards like "Next 3 weeks", "Deliveries today", "Cost curve".
// Press Customize to drag them around, change their size, remove them, or add
// others from the gallery. Your layout is saved to your account, and each role
// starts with a sensible default (a superintendent sees field widgets first, an
// executive sees money first).
//
// On a live site a widget (or a banner figure) whose system isn't connected yet says
// what it's waiting for instead of showing zeros that look real (see `waits`).
//
// To add a new widget: add an entry to WIDGETS below with an id, title, icon,
// the tool permission it needs, and a render(data) function.
// ============================================================================

import { api } from '../core/api.js';
import { date, dateFull, dow, html, money, moneyShort, monthLabel, mount, parseDate, pct, raw, relDays, todayIso } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { can, clearPref, getPref, setPref, state, tool } from '../core/store.js';
import { statusPill } from '../shell/page.js';
import { barChart, lineChart, segmentBar } from '../ui/charts.js';
import { sortable } from '../ui/dnd.js';
import { icon } from '../ui/icons.js';
import { menu, openModal, toast } from '../ui/overlay.js';
import { scorecardWidget } from './scorecard.js';

const SIZES = [['s', 'Small'], ['m', 'Medium'], ['l', 'Large'], ['xl', 'Extra large'], ['full', 'Full width']];
const TONE = { 'On track': 'ok', 'At risk': 'warn', Behind: 'crit' };

const DEFAULTS = {
  superintendent: ['lookahead:xl', 'weather:m', 'deliveries:l', 'inspections:l', 'manpower:l', 'rfis:l', 'feed:m', 'links:m', 'checks:m'],
  project_manager: ['lookahead:xl', 'checks:m', 'scorecard:l', 'sub_health:l', 'submittals_risk:l', 'rfis:l', 'submittal_status:l', 'feed:l', 'milestones:m', 'deliveries:m', 'links:m'],
  executive: ['s_curve:xl', 'checks:m', 'scorecard:l', 'sub_health:l', 'budget_cats:l', 'milestones:l', 'submittals_risk:l', 'rfis:l'],
  scheduler: ['lookahead:xl', 'milestones:m', 'checks:l', 'scorecard:l', 'sub_health:l', 'submittals_risk:l', 'feed:m', 'links:m'],
  admin: ['lookahead:xl', 'checks:m', 'scorecard:l', 'sub_health:l', 's_curve:l', 'manpower:l', 'submittals_risk:l', 'rfis:l', 'deliveries:m', 'inspections:m', 'feed:m'],
  viewer: ['lookahead:xl', 'milestones:m', 'rfis:l', 'feed:l'],
};
// Widgets added after people saved their own layouts: shown to each person once (if their role's
// default has it), after that it's theirs to keep or remove.
const INTRODUCED = ['scorecard', 'sub_health'];

// ---------------------------------------------------------------------------- the widgets
// Each: { title, icon, needs (tool id), link (tool id), blurb, render(d, pid) -> { body, after?(el) } }
const WIDGETS = {
  lookahead: {
    title: 'Next 3 weeks', icon: 'calendar-range', needs: 'schedule', link: 'lookahead', blurb: 'Work in progress and starting soon, from the schedule.',
    render: (d) => {
      const items = d.report.schedule.lookahead || [];
      if (!items.length) return { body: empty('Nothing scheduled in the next three weeks.') };
      const start = parseDate(todayIso()); start.setDate(start.getDate() - 7);
      const span = 35;
      const x = (s) => Math.max(0, Math.min(100, ((parseDate(s) - start) / 86400000 / span) * 100));
      return { body: html`<div class="mini-gantt">${items.slice(0, 12).map((a) => html`<div class="mg-row">
        <span class="ellipsis" title="${a.code} ${a.name}"><span class="muted">${a.code}</span> ${a.name}</span>
        <div class="mg-track"><span class="mg-today" style="left:${x(todayIso())}%"></span>
          <span class="mg-bar ${a.critical ? 'crit' : ''}" style="left:${x(a.start)}%;width:${Math.max(1.5, x(a.finish) - x(a.start) + 100 / span)}%"
            title="${date(a.start)} – ${date(a.finish)}${a.critical ? ', critical' : ''}"><span class="done" style="width:${a.pct}%"></span></span></div></div>`)}</div>
        <div class="row small muted" style="padding:8px 16px;gap:14px"><span class="row" style="gap:5px"><i class="dot" style="background:var(--crit)"></i>Critical path</span>
        <span class="row" style="gap:5px"><i class="dot" style="background:var(--ajax-300)"></i>Has float</span><span>Darker part = done</span></div>` };
    },
  },
  milestones: {
    title: 'Milestones', icon: 'flag', needs: 'schedule', link: 'schedule', blurb: 'Key dates: baseline vs forecast.',
    render: (d) => ({ body: html`<div class="w-list">${(d.report.schedule.milestones || []).map((m) => html`<div class="w-row">
      <span class="dot ${m.actual ? 'dot-ok' : m.variance_days > 0 ? 'dot-crit' : 'dot-ajax'}"></span>
      <div class="w-main"><b>${m.name}</b><small>${m.actual ? 'Done' : 'Baseline'} ${date(m.baseline)}</small></div>
      <div class="w-side">${date(m.forecast)}${!m.actual && m.variance_days ? html`<div class="${m.variance_days > 0 ? 't-crit' : 't-ok'} small">${m.variance_days > 0 ? '+' : ''}${m.variance_days} days</div>` : ''}</div></div>`)}</div>` }),
  },
  checks: {
    title: 'Data checks', icon: 'shield-check', needs: 'status_report', link: 'status_report', blurb: 'Do Procore, P6 and CMiC agree with each other?',
    render: (d) => ({ body: html`<div class="w-list">${d.report.checks.map((c) => html`<div class="check-row ${c.level}">
      ${raw(icon(c.ok ? 'circle-check' : c.level === 'warn' ? 'triangle-alert' : 'circle-x', 16))}
      <div class="grow"><div class="strong">${c.label}</div><div class="small muted">${c.detail}</div></div></div>`)}</div>` }),
  },
  s_curve: {
    title: 'Cost curve', icon: 'chart-line', needs: 'budget', link: 'billing', blurb: 'Planned vs actual cost and billings by month.',
    render: (d) => {
      const s = d.report.financial.s_curve;
      if (!s.length) return { body: empty('No month-end figures yet.') };
      return { body: html`<div class="panel-body"><div data-chart></div></div>`, after: (el) => lineChart(el.querySelector('[data-chart]'), {
        labels: s.map((p) => monthLabel(p.period)),
        series: [
          { name: 'Planned cost', color: 'var(--series-ref)', dashed: true, values: s.map((p) => p.planned / 100) },
          { name: 'Actual cost', color: 'var(--series-1)', values: s.map((p) => p.actual / 100) },
          { name: 'Billed', color: 'var(--series-2)', values: s.map((p) => p.billed / 100) },
        ], format: (v) => moneyShort(v * 100), height: 230 }) };
    },
  },
  budget_cats: {
    title: 'Budget by category', icon: 'wallet', needs: 'budget', link: 'budget', blurb: 'Forecast cost against budget by category.',
    render: (d) => {
      const cats = Object.entries(d.report.financial.by_category).sort((a, b) => b[1].budget - a[1].budget);
      const max = Math.max(...cats.map(([, c]) => Math.max(c.budget, c.projected)));
      return { body: html`<div class="panel-body"><div class="hbars">${cats.map(([name, c]) => html`<div class="hbar">
        <span class="ellipsis">${name}</span><div class="track"><span style="width:${(c.projected / max) * 100}%;background:${c.projected > c.budget ? 'var(--crit)' : 'var(--series-1)'}"></span><i style="left:${(c.budget / max) * 100}%" title="Budget"></i></div>
        <span class="v ${c.projected > c.budget ? 't-crit' : ''}">${moneyShort(c.projected)}</span></div>`)}</div>
        <div class="small muted" style="margin-top:10px">Bar = forecast cost; tick = budget. Red means forecast is over budget.</div></div>` };
    },
  },
  manpower: {
    title: 'Manpower, last 30 days', icon: 'users-round', needs: 'daily_log', link: 'daily_log', blurb: 'Workers on site per day from daily logs.',
    render: (d) => {
      const s = d.report.field.manpower_series;
      if (!s.length) return { body: empty('No daily logs yet.') };
      return { body: html`<div class="panel-body"><div class="row small muted" style="margin-bottom:6px">Averaging <b class="t-ajax" style="margin:0 4px">${d.report.field.avg_workers_7d}</b> workers a day this week</div><div data-chart></div></div>`,
        after: (el) => barChart(el.querySelector('[data-chart]'), { labels: s.map((p) => date(p.date)), series: [{ name: 'Workers', color: 'var(--series-1)', values: s.map((p) => p.workers) }], height: 170 }) };
    },
  },
  deliveries: {
    title: 'Deliveries today', icon: 'truck', needs: 'deliveries', link: 'deliveries', blurb: "Today's gate schedule.",
    render: (d) => {
      const today = (d.deliveries || []).filter((x) => x.delivery_date === todayIso());
      if (!today.length) return { body: empty('No deliveries booked today.') };
      return { body: html`<div class="w-list">${today.map((x) => html`<div class="w-row"><span class="tag">${x.slot_start}</span>
        <div class="w-main"><b>${x.material}</b><small>${x.company}, ${x.gate}</small></div>${statusPill(x.status)}</div>`)}</div>` };
    },
  },
  inspections: {
    title: 'Upcoming inspections', icon: 'clipboard-check', needs: 'inspections', link: 'inspections', blurb: 'Requested and scheduled AHJ inspections.',
    render: (d) => {
      // From the status report when it's on; otherwise straight from the Inspections list (a live site before any
      // system is connected still has its own inspections).
      const up = d.report ? d.report.field.inspections_upcoming : (d.inspections || [])
        .filter((i) => ['Requested', 'Scheduled'].includes(i.status) && i.scheduled_date)
        .map((i) => ({ type: i.inspection_type, date: i.scheduled_date, status: i.status }))
        .sort((a, b) => a.date.localeCompare(b.date)).slice(0, 6);
      return { body: up.length ? html`<div class="w-list">${up.map((i) => html`<div class="w-row"><div class="w-date"><b>${parseDate(i.date).getDate()}</b><small>${dow(i.date)}</small></div>
        <div class="w-main"><b>${i.type}</b><small>${relDays(i.date)}</small></div>${statusPill(i.status)}</div>`)}</div>` : empty('Nothing requested or scheduled.') };
    },
  },
  rfis: {
    title: 'Oldest open RFIs', icon: 'message-circle-question', needs: 'rfis', link: 'rfis', blurb: 'Questions waiting longest for an answer.',
    render: (d, pid) => {
      const r = d.report.rfis;
      return { body: html`<div class="row small" style="padding:10px 16px 2px;gap:16px"><span><b>${r.open}</b> open</span><span class="${r.overdue ? 't-crit' : ''}"><b>${r.overdue}</b> overdue</span>
        <span class="muted">answered in ${r.avg_days_to_answer ?? '—'} days on average</span></div>
        ${r.oldest_open.length ? html`<div class="w-list">${r.oldest_open.map((x) => html`<a class="w-row" href="${projectLink(pid, 'rfis', { open: x.id })}"><span class="tag">${String(x.number).padStart(3, '0')}</span>
          <div class="w-main"><b>${x.subject}</b><small>${x.ball_in_court || 'Unassigned'}</small></div><div class="w-side ${x.days_open > 10 ? 't-crit' : ''}">${x.days_open} days</div></a>`)}</div>` : empty('No open RFIs.')}` };
    },
  },
  submittals_risk: {
    title: 'Submittals at risk', icon: 'triangle-alert', needs: 'submittals', link: 'submittals', blurb: 'Approval + lead time lands after the install date.',
    render: (d, pid) => {
      const r = d.report.submittals.at_risk;
      return { body: r.length ? html`<div class="w-list">${r.map((x) => html`<a class="w-row" href="${projectLink(pid, 'submittals', { open: x.id })}">
        <div class="w-main"><b>${x.title}</b><small>Feeds ${x.activity}</small></div>
        <div class="w-side"><div class="t-crit strong">${x.days_short} days late</div><small class="muted">needed ${date(x.need_by)}</small></div></a>`)}</div>`
        : empty('Every open submittal fits its install date.', 'circle-check') };
    },
  },
  scorecard: {
    title: 'Monthly scorecard', icon: 'clipboard-list', needs: 'scorecard', link: 'scorecard', blurb: "This month's deliverables to the region (IOR checklist).",
    render: (d, pid) => ({ body: scorecardWidget(d.scorecard, pid) }),
  },
  sub_health: {
    title: 'Submittal & RFI health', icon: 'heart-pulse', needs: 'submittal_health', link: 'submittal_health', blurb: 'Open items that threaten the work they feed.',
    render: (d, pid) => {
      const h = d.health;
      if (!h) return { body: empty('Health report unavailable.') };
      const tone = h.health_index === null ? '' : h.health_index >= 80 ? 't-ok' : h.health_index >= 60 ? 't-warn' : 't-crit';
      const sev = { Critical: 'crit', 'At risk': 'warn', Watch: 'info', 'Data gap': '' };
      return { body: html`<div class="row" style="padding:12px 16px 6px;gap:18px;align-items:flex-end">
          <div class="kpi"><span class="kpi-value ${tone}">${h.health_index ?? 'N/A'}</span><span class="kpi-sub">health index</span></div>
          <span class="small"><b class="${h.counts.Critical ? 't-crit' : ''}">${h.counts.Critical}</b> critical</span><span class="small"><b>${h.counts['At risk']}</b> at risk</span>
          <span class="small muted">${h.open_submittals} submittals, ${h.open_rfis} RFIs open</span></div>
        ${h.top.length ? html`<div class="w-list">${h.top.map((x) => html`<a class="w-row" href="${x.ref ? projectLink(pid, x.type === 'RFI' ? 'rfis' : 'submittals', { open: x.ref }) : projectLink(pid, 'submittal_health')}">
          ${statusPill(x.severity, sev[x.severity] ?? '')}<div class="w-main"><b>${x.title}</b><small>${x.reason}</small></div>
          <div class="w-side">${x.need_by ? html`need ${date(x.need_by)}` : ''}</div></a>`)}</div>` : empty('Nothing threatens the work in the next 6 weeks.', 'circle-check')}` };
    },
  },
  submittal_status: {
    title: 'Submittals by status', icon: 'file-check', needs: 'submittals', link: 'submittals', blurb: 'Where every submittal sits right now.',
    render: (d) => {
      const s = d.report.submittals;
      const segs = [
        ['Draft', 'var(--line-strong)'], ['Open', 'var(--series-3)'], ['Submitted', 'var(--series-1)'], ['Revise & Resubmit', 'var(--warn)'],
        ['Approved', 'var(--series-2)'], ['Approved as Noted', '#5FC9B0'], ['Closed', 'var(--faint)'],
      ].map(([k, c]) => ({ label: k, value: s.by_status[k] || 0, color: c }));
      return { body: html`<div class="panel-body">${raw(segmentBar(segs))}
        <div class="row small" style="margin-top:14px;gap:18px"><span><b>${s.overdue_from_subs}</b> overdue from subs</span><span><b>${s.overdue_from_design}</b> late from design</span>
        <span class="muted">${s.avg_review_days ?? '—'} day average review</span></div></div>` };
    },
  },
  feed: {
    title: 'Recent activity', icon: 'history', needs: 'home', link: null, blurb: 'What changed on the job lately.',
    render: (d) => {
      const ic = { rfi: 'message-circle-question', submittal: 'file-check', daily_log: 'notebook-pen', inspection: 'clipboard-check', schedule: 'chart-gantt', delivery: 'truck' };
      return { body: (d.feed || []).length ? html`<div class="w-list">${d.feed.slice(0, 9).map((f) => html`<a class="w-row" href="${f.link}">${raw(icon(ic[f.kind] || 'circle-dot', 15))}
        <div class="w-main"><b style="font-weight:500">${f.text}</b></div><div class="w-side muted">${relDays(f.date)}</div></a>`)}</div>` : empty('Nothing new in the last 10 days.') };
    },
  },
  weather: {
    title: 'Site weather', icon: 'cloud-sun', needs: 'daily_log', link: 'daily_log', blurb: 'From the latest daily log.',
    render: (d) => {
      const w = d.weather;
      if (!w) return { body: empty('No weather logged yet.') };
      const ic = /rain|shower/i.test(w.pm) ? 'cloud-rain' : /thunder/i.test(w.pm) ? 'cloud-lightning' : /cloud/i.test(w.pm) ? 'cloud' : 'sun-medium';
      return { body: html`<div class="weather">${raw(icon(ic, 44))}<div><div class="temp">${w.high}°</div><div class="muted small">Low ${w.low}°</div></div>
        <div class="col small" style="gap:3px;margin-left:auto"><span>AM ${w.am}</span><span>PM ${w.pm}</span><span class="muted">Wind ${w.wind ?? '—'} mph, rain ${w.precip ?? 0} in</span></div></div>
        <div class="small muted" style="padding:0 16px 12px">Logged ${dateFull(d.weatherDate)}</div>` };
    },
  },
  links: {
    title: 'Quick links', icon: 'link', needs: 'home', link: null, blurb: 'Jump out to the systems behind AjaxOS.',
    render: (d) => ({ body: html`<div class="w-list">
      ${d.ahj?.portal_url ? html`<a class="w-row" href="${d.ahj.portal_url}" target="_blank" rel="noopener">${raw(icon('landmark', 16))}<div class="w-main"><b>${d.ahj.name}</b><small>Inspection portal</small></div>${raw(icon('external-link', 14))}</a>` : ''}
      ${['Procore project', 'P6 schedule (EPPM)', 'CMiC job', 'Project Teams channel'].map((l) => html`<button class="w-row" style="border:0;background:none;width:100%;text-align:left;cursor:pointer" data-uc="${l} link">${raw(icon('external-link', 16))}<div class="w-main"><b>${l}</b><small>Opens once the connector is live</small></div></button>`)}
    </div>` }),
  },
};

/** One line of the banner's details with separators, skipping blanks (a project added by hand may have few). */
function metaLine(parts) {
  const filled = parts.filter(Boolean);
  return filled.length ? html`<div class="pmeta">${filled.map((x, i) => html`${i ? raw('<span class="sep"></span>') : ''}<span>${x}</span>`)}</div>` : '';
}

// Widgets that draw from the status report; on a live site with no system connected yet (no report) they wait too.
const USES_REPORT = new Set(['lookahead', 'milestones', 'checks', 's_curve', 'budget_cats', 'manpower', 'rfis', 'submittals_risk', 'submittal_status']);

/** On a live site: what a tool is waiting for ("Waits for Primavera P6 or Outbuild"), or '' when it's on. */
function waits(toolId) {
  const t = tool(toolId);
  if (!t || t.status === 'live') return '';
  return t.waiting_for?.length ? `Waits for ${t.waiting_for.join(' or ')}` : 'Not built yet';
}

/** A small 'nothing here' message with an icon, for an empty widget. */
function empty(text, ic = 'circle-dot') {
  return html`<div class="empty small">${raw(icon(ic, 22))}<span>${text}</span></div>`;
}

// ---------------------------------------------------------------------------- page
export async function render(ctx) {
  const p = ctx.project;
  const pid = p.id;
  const key = 'home:layout';
  const allowed = (id) => WIDGETS[id] && can(WIDGETS[id].needs);
  const defaults = () => (DEFAULTS[state.user.role] || DEFAULTS.viewer).map((s) => { const [id, size] = s.split(':'); return { id, size }; }).filter((w) => allowed(w.id));
  let layout = (getPref(key) || defaults()).filter((w) => allowed(w.id));
  if (getPref(key)) { // a saved layout: introduce new widgets once
    const seen = getPref('home:introduced', []);
    const fresh = INTRODUCED.filter((id) => !seen.includes(id) && !layout.some((w) => w.id === id));
    if (fresh.length) {
      defaults().filter((w) => fresh.includes(w.id)).forEach((w) => layout.splice(1, 0, w));
      setPref(key, layout);
      setPref('home:introduced', [...seen, ...fresh]);
    }
  }
  let editing = ctx.route.query.customize === '1';

  // Load everything the widgets need in parallel; a widget whose data failed simply shows less.
  const [report, feed, dels, logs, ins, card, health] = await Promise.allSettled([
    waits('status_report') ? Promise.resolve(null) : api.get(`/api/projects/${pid}/status-report`),
    api.get(`/api/projects/${pid}/feed`),
    can('deliveries') ? api.get(`/api/projects/${pid}/deliveries`) : Promise.resolve(null),
    can('daily_log') && !waits('daily_log') ? api.get(`/api/projects/${pid}/daily-logs`) : Promise.resolve([]),
    can('inspections') ? api.get(`/api/projects/${pid}/inspections`) : Promise.resolve(null),
    can('scorecard') ? api.get(`/api/projects/${pid}/scorecard`) : Promise.resolve(null),
    can('submittal_health') ? api.get(`/api/projects/${pid}/health/summary`) : Promise.resolve(null),
  ]);
  if (!ctx.isCurrent()) return;
  if (report.status !== 'fulfilled' && !waits('status_report')) throw report.reason;
  const lastLog = (logs.value || []).filter((l) => l.weather).at(-1);
  const data = { report: report.value, feed: feed.value || [], deliveries: dels.value?.deliveries || [], weather: lastLog?.weather,
    weatherDate: lastLog?.date, ahj: ins.value?.ahj, inspections: ins.value?.inspections, scorecard: card.value, health: health.value };
  const r = data.report;
  const money_ = can('budget');

  mount(ctx.main, html`<div class="page">
    <section class="phero">
      <div class="pbanner" style="--h:${p.accent_hue}">
        <div class="pbig">${p.number}<small>${p.stage}</small></div>
        <div class="grow" style="min-width:0"><h1>${p.name}</h1>
          ${metaLine([[p.address, p.city, p.state].filter(Boolean).join(', '), p.client, p.sector, p.delivery_method])}
          ${metaLine([p.project_manager && `PM ${p.project_manager}`, p.superintendent && `Superintendent ${p.superintendent}`, p.project_executive && `PX ${p.project_executive}`])}</div>
        <div class="hero-actions">
          <button class="btn" data-act="customize">${raw(icon('layout-dashboard', 16))}Customize</button>
          ${can('status_report') && !waits('status_report') ? html`<a class="btn" href="${projectLink(pid, 'status_report')}">${raw(icon('file-text', 16))}Status report</a>` : ''}
        </div>
      </div>
      <div class="phero-stats">${heroStats()}</div>
    </section>
    <div data-slot="bar"></div>
    <div class="dash" data-slot="dash"></div>
  </div>`);

  /**
   * The banner figures. Each comes from a system (schedule from P6, money from CMiC, checks from all of them); on a
   * live site one whose system isn't connected shows a dash and what it waits for, never a zero that looks real.
   */
  function heroStats() {
    const off = (label, why) => html`<div class="kpi"><span class="kpi-label">${label}</span><span class="kpi-value muted">—</span><span class="kpi-sub">${why}</span></div>`;
    const sched = waits('schedule'), cost = waits('budget'), checks = waits('status_report');
    return html`
      ${!r ? off('Project health', checks)
        : html`<div class="kpi"><span class="kpi-label">Project health</span><span class="kpi-value" style="font-size:20px;margin-top:4px">${statusPill(r.health.status, TONE[r.health.status])}</span><span class="kpi-sub">${r.health.reasons[0] || 'Schedule and budget on target'}</span></div>`}
      ${sched || !r ? off('Complete', sched || checks)
        : html`<div class="kpi"><span class="kpi-label">Complete</span><span class="kpi-value">${pct(r.schedule.pct_complete)}</span><span class="kpi-sub">plan says ${pct(r.schedule.planned_pct)}</span></div>`}
      ${sched || !r ? off('Forecast finish', sched || checks)
        : html`<div class="kpi"><span class="kpi-label">Forecast finish</span><span class="kpi-value">${date(r.schedule.forecast_finish)}</span>
          <span class="kpi-sub ${r.schedule.variance_days > 0 ? 't-crit' : 't-ok'}">${r.schedule.variance_days > 0 ? `${r.schedule.variance_days} working days late` : 'on or ahead of contract'}</span></div>`}
      ${cost || !r ? off('Contract value', cost || checks)
        : html`<div class="kpi"><span class="kpi-label">Contract value</span><span class="kpi-value">${moneyShort(p.contract_value_cents)}</span><span class="kpi-sub">${money_ ? `${moneyShort(r.financial.co_pending)} pending changes` : 'incl. approved changes'}</span></div>`}
      ${!money_ ? '' : cost || !r ? off('Forecast vs budget', cost || checks)
        : html`<div class="kpi"><span class="kpi-label">Forecast vs budget</span><span class="kpi-value ${r.financial.projected_variance < 0 ? 't-crit' : ''}">${moneyShort(r.financial.projected_variance)}</span><span class="kpi-sub">${money(r.financial.cost_to_date)} spent</span></div>`}
      ${!r ? off('Data checks', checks)
        : html`<div class="kpi"><span class="kpi-label">Data checks</span><span class="kpi-value">${r.checks_passed}/${r.checks.length}</span><span class="kpi-sub">systems agree</span></div>`}`;
  }

  const dash = ctx.main.querySelector('[data-slot=dash]');
  const bar = ctx.main.querySelector('[data-slot=bar]');

  const save = () => setPref(key, layout);
  const drawBar = () => {
    mount(bar, editing ? html`<div class="customize-bar">${raw(icon('move', 18))}<span class="grow">Drag widgets to rearrange them. Use the buttons on each widget to resize or remove it.</span>
      <button class="btn btn-sm" data-act="add">${raw(icon('plus', 15))}Add widget</button>
      <button class="btn btn-sm btn-ghost" data-act="reset">Reset to default</button>
      <button class="btn btn-sm btn-primary" data-act="done">Done</button></div>` : '');
  };
  const drawDash = () => {
    dash.classList.toggle('editing', editing);
    dash.innerHTML = '';
    layout.forEach((w) => {
      const def = WIDGETS[w.id];
      let out;
      const waiting = waits(def.needs) || (def.needs !== 'status_report' && data.report === null && USES_REPORT.has(w.id) ? waits('status_report') : '');
      if (waiting) out = { body: empty(`${waiting}.`, 'plug') };
      else {
        try { out = def.render(data, pid); } catch (e) { console.error(e); out = { body: empty("This widget couldn't draw.") }; }
      }
      const node = document.createElement('section');
      node.className = 'panel widget';
      node.dataset.id = w.id;
      node.dataset.size = w.size;
      node.innerHTML = String(html`<div class="panel-head">${raw(icon(def.icon, 17))}<h3>${def.title}</h3>
        ${def.link && can(def.link) ? html`<a class="w-link" href="${projectLink(pid, def.link)}">Open</a>` : ''}
        <div class="w-tools"><button class="btn btn-ghost btn-icon btn-sm" data-wact="size" aria-label="Resize">${raw(icon('maximize-2', 14))}</button>
          <button class="btn btn-ghost btn-icon btn-sm" data-wact="remove" aria-label="Remove">${raw(icon('x', 15))}</button></div></div>
        <div class="w-body">${out.body}</div>`);
      dash.append(node);
      out.after?.(node);
    });
    if (!layout.length) mount(dash, html`<div class="panel" style="grid-column:span 12"><div class="empty">${raw(icon('layout-dashboard', 28))}<span>Your dashboard is empty.</span><button class="btn btn-primary" data-act="add">Add widgets</button></div></div>`);
  };

  const gallery = () => {
    const unused = Object.entries(WIDGETS).filter(([id]) => allowed(id) && !layout.some((w) => w.id === id));
    const m = openModal({ title: 'Add a widget', wide: true, body: unused.length ? html`<div class="widget-gallery">${unused.map(([id, w]) => html`<button class="gallery-item" data-add="${id}">${raw(icon(w.icon, 20))}<span><b>${w.title}</b><small>${w.blurb}</small></span></button>`)}</div>`
      : html`<div class="empty">Every widget you can use is already on your dashboard.</div>` });
    m.root.addEventListener('click', (e) => {
      const b = e.target.closest('[data-add]');
      if (!b) return;
      layout.push({ id: b.dataset.add, size: 'm' });
      save(); drawDash(); m.close();
      toast(`${WIDGETS[b.dataset.add].title} added`, 'ok');
    });
  };

  const page = ctx.main.querySelector('.page'); // listen on the page (not #main, which outlives this page)
  page.addEventListener('click', (e) => {
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'customize') { editing = !editing; setQuery({ customize: editing ? 1 : null }); drawBar(); drawDash(); }
    if (act === 'done') { editing = false; setQuery({ customize: null }); drawBar(); drawDash(); toast('Dashboard saved', 'ok'); }
    if (act === 'add') gallery();
    if (act === 'reset') { layout = defaults(); clearPref(key); drawDash(); toast('Dashboard reset to the default for your role'); }
    const wact = e.target.closest('[data-wact]');
    if (wact) {
      const id = wact.closest('.widget').dataset.id;
      if (wact.dataset.wact === 'remove') { layout = layout.filter((w) => w.id !== id); save(); drawDash(); }
      if (wact.dataset.wact === 'size') {
        menu(wact, SIZES.map(([s, label]) => ({ label, icon: layout.find((w) => w.id === id).size === s ? 'check' : 'square', onClick: () => {
          layout.find((w) => w.id === id).size = s; save(); drawDash();
        } })), { align: 'right' });
      }
    }
  });
  const stopDnd = sortable(dash, { items: '.widget', enabled: () => editing, onEnd: (ids) => {
    layout = ids.map((id) => layout.find((w) => w.id === id)); save();
  } });

  drawBar();
  drawDash();
  return stopDnd;
}
