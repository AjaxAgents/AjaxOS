// ============================================================================
// Project Status Report: one validated report built from every system.
//
// ELI5: press the page open and the report is built from the latest data -
// schedule from P6, submittals/RFIs/logs from Procore, money from CMiC - then
// fact-checked (do the systems agree?). "Save snapshot" freezes a copy with today's
// date so last month's report never changes. "Print / PDF" uses the browser's
// print dialog with a clean, paper-friendly layout.
//
// The same render function draws a live report or a frozen snapshot, so they
// always look identical.
// ============================================================================

import { api } from '../core/api.js';
import { date, dateLong, html, money, moneyShort, monthLabel, mount, pct, raw, timeAgo } from '../core/dom.js';
import { can } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { sourceLabel } from '../shell/shell.js';
import { barChart, lineChart, segmentBar } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { printPage, toast } from '../ui/overlay.js';

const TONE = { 'On track': 'ok', 'At risk': 'warn', Behind: 'crit' };

/**
 * The Status Report page: the live report (schedule, submittals, RFIs, field, money and the cross-system checks), saved
 * snapshots, and print.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('status_report', 'write');
  let [report, snaps] = await Promise.all([api.get(`/api/projects/${pid}/status-report`), api.get(`/api/projects/${pid}/status-report/snapshots`)]);
  if (!ctx.isCurrent()) return;
  let viewing = null; // null = live, else snapshot meta

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'Status Report', actions: html`
      <button class="btn" data-act="refresh">${raw(icon('refresh-cw', 16))}Refresh</button>
      ${write ? html`<button class="btn" data-act="snap">${raw(icon('save', 16))}Save snapshot</button>` : ''}
      <button class="btn" data-uc="Monthly report schedule" data-uc-note="Generate and email this report automatically on the first business day of each month.">${raw(icon('calendar-clock', 16))}Schedule monthly</button>
      <button class="btn btn-primary" data-act="print">${raw(icon('printer', 16))}Print / PDF</button>` })}
    <div class="split" style="grid-template-columns:minmax(0,1fr) 280px">
      <div data-slot="sheet"></div>
      <aside class="panel rp-history"><div class="panel-head">${raw(icon('history', 17))}<h3>Report history</h3></div><div class="w-list" data-slot="snaps"></div></aside>
    </div></div>`);
  const page = ctx.main.querySelector('.page');

  const drawSnaps = () => mount(page.querySelector('[data-slot=snaps]'), html`
    <button class="w-row rp-snap ${viewing ? '' : 'cur'}" data-snap="live"><span class="dot dot-ajax"></span><div class="w-main"><b>Live report</b><small>Built from the latest data</small></div></button>
    ${snaps.map((s) => html`<button class="w-row rp-snap ${viewing?.id === s.id ? 'cur' : ''}" data-snap="${s.id}"><span class="dot dot-${TONE[s.health] || 'ajax'}"></span>
      <div class="w-main"><b>${s.title}</b><small>${s.kind === 'monthly' ? 'Monthly' : 'On demand'}, ${s.created_by}, ${timeAgo(s.created_at)}</small></div></button>`)}
    ${snaps.length ? '' : html`<div class="empty small">No saved snapshots yet.</div>`}`);

  const drawSheet = () => {
    const r = report;
    const s = r.schedule, sub = r.submittals, rf = r.rfis, fl = r.field, fin = r.financial;
    const segs = [['Draft', 'var(--line-strong)'], ['Open', 'var(--series-3)'], ['Submitted', 'var(--series-1)'], ['Revise & Resubmit', 'var(--warn)'],
      ['Approved', 'var(--series-2)'], ['Approved as Noted', '#5FC9B0'], ['Closed', 'var(--faint)']].map(([k, c]) => ({ label: k, value: sub.by_status[k] || 0, color: c }));
    mount(page.querySelector('[data-slot=sheet]'), html`<article class="sheet">
      ${viewing ? html`<div class="callout" style="margin-bottom:18px">${raw(icon('lock', 17))}<div class="small"><b>Frozen snapshot: ${viewing.title}.</b> Saved by ${viewing.created_by}. These numbers will not change.</div></div>` : ''}
      <header class="rp-head">
        <img src="static/img/ajax-logo-blue.png" alt="Ajax Building Company" class="rp-logo">
        <div class="grow"><div class="muted small">Project Status Report</div><h1>${r.project.number} ${r.project.name}</h1>
          <div class="muted small">${r.project.city}, ${r.project.state}<span class="sep"></span>${r.project.client}<span class="sep"></span>As of ${dateLong(r.as_of)}</div></div>
        <div class="rp-health ${TONE[r.health.status]}"><small>Overall</small><b>${r.health.status}</b></div>
      </header>
      ${r.health.reasons.length ? html`<p class="rp-lede">${r.health.reasons.map((x) => x[0].toUpperCase() + x.slice(1)).join('. ')}.</p>` : html`<p class="rp-lede">Schedule and budget are on target.</p>`}
      <div class="rp-sources">${r.sources.map((src) => html`<span class="pill plain"><span class="dot ${src.mode === 'live' ? 'dot-ok' : 'dot-warn'}"></span>${src.label}: ${src.mode === 'live' ? (src.last_sync ? `synced ${timeAgo(src.last_sync)}` : 'connected') : 'demo data'}</span>`)}</div>

      <div class="rp-kpis">
        <div class="kpi"><span class="kpi-label">Complete</span><span class="kpi-value">${pct(s.pct_complete)}</span><span class="kpi-sub">plan ${pct(s.planned_pct)}</span></div>
        <div class="kpi"><span class="kpi-label">Forecast finish</span><span class="kpi-value">${date(s.forecast_finish)}</span><span class="kpi-sub ${s.variance_days > 0 ? 't-crit' : ''}">${s.variance_days > 0 ? `${s.variance_days} working days late` : 'meets contract'}</span></div>
        ${fin ? html`<div class="kpi"><span class="kpi-label">Forecast vs budget</span><span class="kpi-value ${fin.projected_variance < 0 ? 't-crit' : ''}">${moneyShort(fin.projected_variance)}</span><span class="kpi-sub">on ${moneyShort(fin.revised_budget)} budget</span></div>` : ''}
        <div class="kpi"><span class="kpi-label">Open RFIs</span><span class="kpi-value">${rf.open}</span><span class="kpi-sub">${rf.overdue} overdue</span></div>
        <div class="kpi"><span class="kpi-label">Submittals at risk</span><span class="kpi-value">${sub.at_risk.length}</span><span class="kpi-sub">${sub.open + sub.with_design} open</span></div>
        <div class="kpi"><span class="kpi-label">Data checks</span><span class="kpi-value">${r.checks_passed}/${r.checks.length}</span><span class="kpi-sub">systems agree</span></div>
      </div>

      <section class="rp-sec"><h2>${raw(icon('shield-check', 18))}Validation</h2>
        <p class="muted small">Cross-checks between the systems. Anything that doesn't hold is listed here, not buried.</p>
        <div class="rp-checks">${r.checks.map((c) => html`<div class="check-row ${c.level}">${raw(icon(c.ok ? 'circle-check' : c.level === 'warn' ? 'triangle-alert' : 'circle-x', 16))}
          <div class="grow"><div class="strong">${c.label}</div><div class="small muted">${c.detail}</div></div><div class="sys">${c.systems.map((x) => html`<span class="tag">${x}</span>`)}</div></div>`)}</div></section>

      <section class="rp-sec"><h2>${raw(icon('chart-gantt', 18))}Schedule</h2>
        <div class="rp-prog"><div class="row small"><b>${pct(s.pct_complete, 1)} complete</b><span class="muted right">baseline plan for today: ${pct(s.planned_pct, 1)}</span></div>
          <div class="bar" style="height:10px"><span style="width:${s.pct_complete}%"></span><i style="left:${s.planned_pct}%"></i></div></div>
        <div class="row small" style="gap:20px;margin:12px 0"><span><b>${s.critical_count}</b> critical activities open</span><span><b>${s.negative_float_count}</b> with negative float</span><span>Contract completion <b>${dateLong(s.contract_completion)}</b></span></div>
        <table class="dt rp-table"><thead><tr><th>Milestone</th><th>Baseline</th><th>Forecast / actual</th><th class="num">Variance</th></tr></thead><tbody>
          ${s.milestones.map((m) => html`<tr><td>${m.name}</td><td>${dateLong(m.baseline)}</td><td>${dateLong(m.forecast)}${m.actual ? html` <span class="pill pill-ok plain">Done</span>` : ''}</td>
            <td class="num ${m.variance_days > 0 ? 't-crit strong' : ''}">${m.variance_days === null ? '' : `${m.variance_days > 0 ? '+' : ''}${m.variance_days} d`}</td></tr>`)}</tbody></table></section>

      <section class="rp-sec"><h2>${raw(icon('file-check', 18))}Submittals and RFIs</h2>
        <div class="grid grid-2">
          <div>${raw(segmentBar(segs))}<div class="row small" style="gap:16px;margin-top:12px"><span><b>${sub.overdue_from_subs}</b> overdue from subs</span><span><b>${sub.overdue_from_design}</b> late from design</span><span>${sub.avg_review_days ?? '—'} day avg review</span></div></div>
          <div class="rp-mini"><div><b>${rf.open}</b><small>open RFIs</small></div><div><b class="${rf.overdue ? 't-crit' : ''}">${rf.overdue}</b><small>overdue</small></div>
            <div><b>${rf.avg_days_to_answer ?? '—'}</b><small>avg days to answer</small></div><div><b>${rf.open_schedule_days}</b><small>days of open schedule impact</small></div></div>
        </div>
        ${sub.at_risk.length ? html`<h3 style="margin:16px 0 8px">Submittals that will land after their install date</h3><table class="dt rp-table"><thead><tr><th>Submittal</th><th>Feeds</th><th>Needed</th><th>Expected on site</th><th class="num">Late by</th></tr></thead><tbody>
          ${sub.at_risk.map((x) => html`<tr><td>${x.number} ${x.title}</td><td>${x.activity}</td><td>${date(x.need_by)}</td><td>${date(x.expected_on_site)}</td><td class="num t-crit strong">${x.days_short} d</td></tr>`)}</tbody></table>` : ''}
        ${rf.oldest_open.length ? html`<h3 style="margin:16px 0 8px">Oldest open RFIs</h3><table class="dt rp-table"><thead><tr><th>RFI</th><th>Subject</th><th>Ball in court</th><th class="num">Days open</th></tr></thead><tbody>
          ${rf.oldest_open.map((x) => html`<tr><td>${String(x.number).padStart(3, '0')}</td><td>${x.subject}</td><td>${x.ball_in_court}</td><td class="num">${x.days_open}</td></tr>`)}</tbody></table>` : ''}
      </section>

      <section class="rp-sec"><h2>${raw(icon('hard-hat', 18))}Field</h2>
        <div class="grid grid-2"><div><div class="small muted" style="margin-bottom:6px">Workers on site per day, last 30 days (average ${fl.avg_workers_7d} this week)</div><div data-chart="manpower"></div></div>
          <div class="rp-mini"><div><b>${fl.logs_last_30}</b><small>daily logs in 30 days</small></div><div><b>${fl.inspection_pass_rate === null ? '—' : pct(fl.inspection_pass_rate)}</b><small>inspection pass rate</small></div>
            <div><b>${fl.deliveries_next_7}</b><small>deliveries next 7 days</small></div><div><b class="${fl.no_shows_30d ? 't-warn' : ''}">${fl.no_shows_30d}</b><small>delivery no-shows, 30 days</small></div></div></div>
        ${fl.inspections_upcoming.length ? html`<div class="small" style="margin-top:12px"><b>Upcoming inspections:</b> ${fl.inspections_upcoming.map((i, k) => html`${k ? ', ' : ''}${i.type} (${date(i.date)})`)}</div>` : ''}
      </section>

      ${fin ? html`<section class="rp-sec"><h2>${raw(icon('wallet', 18))}Financial</h2>
        <table class="dt rp-table"><thead><tr><th>Contract</th><th class="num">Revised budget</th><th class="num">Committed</th><th class="num">Cost to date</th><th class="num">Forecast</th><th class="num">Variance</th></tr></thead>
          <tbody><tr><td>${money(fin.contract_value)}</td><td class="num">${money(fin.revised_budget)}</td><td class="num">${money(fin.committed)}</td><td class="num">${money(fin.cost_to_date)}</td>
            <td class="num">${money(fin.projected_cost)}</td><td class="num ${fin.projected_variance < 0 ? 't-crit strong' : ''}">${money(fin.projected_variance)}</td></tr></tbody></table>
        <div class="small" style="margin:10px 0 14px">Change orders: ${money(fin.co_approved)} approved, ${money(fin.co_pending)} pending (${fin.co_pending_count}).</div>
        <div data-chart="scurve"></div>
        ${fin.billing ? html`<h3 style="margin:16px 0 8px">Billing position, ${dateLong(fin.billing.period_end)}</h3>
          <div class="formulas">${['E1', 'E3', 'E7'].map((k) => { const f = fin.billing.figures[k]; return html`<div class="formula"><div class="row"><span class="tag tag-ajax">${f.rule}</span><b>${f.label}</b></div><code>${f.worked}</code></div>`; })}</div>` : ''}
      </section>` : ''}

      <footer class="rp-foot">Generated by AjaxOS from ${r.sources.map((x) => sourceLabel(x.key)).join(', ')} data. Every figure traces to a source record or a published formula.</footer>
    </article>`);
    const mp = page.querySelector('[data-chart=manpower]');
    if (mp && fl.manpower_series.length) barChart(mp, { labels: fl.manpower_series.map((p) => date(p.date)), series: [{ name: 'Workers', color: 'var(--series-1)', values: fl.manpower_series.map((p) => p.workers) }], height: 150 });
    const sc = page.querySelector('[data-chart=scurve]');
    if (sc && fin?.s_curve.length) {
      lineChart(sc, { labels: fin.s_curve.map((p) => monthLabel(p.period)), format: (v) => moneyShort(v * 100), height: 220, series: [
        { name: 'Planned cost', color: 'var(--series-ref)', dashed: true, values: fin.s_curve.map((p) => p.planned / 100) },
        { name: 'Actual cost', color: 'var(--series-1)', values: fin.s_curve.map((p) => p.actual / 100) },
        { name: 'Billed', color: 'var(--series-2)', values: fin.s_curve.map((p) => p.billed / 100) }] });
    }
  };
  drawSheet();
  drawSnaps();

  page.addEventListener('click', async (e) => {
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'print') printPage();
    if (act === 'refresh') { report = await api.get(`/api/projects/${pid}/status-report`); viewing = null; drawSheet(); drawSnaps(); toast('Report rebuilt from the latest data', 'ok'); }
    if (act === 'snap') {
      const snap = await api.post(`/api/projects/${pid}/status-report/snapshots`, { kind: 'on_demand' });
      snaps = await api.get(`/api/projects/${pid}/status-report/snapshots`);
      drawSnaps();
      toast(`Saved "${snap.title}"`, 'ok');
    }
    const sn = e.target.closest('[data-snap]');
    if (sn) {
      if (sn.dataset.snap === 'live') { report = await api.get(`/api/projects/${pid}/status-report`); viewing = null; }
      else { const got = await api.get(`/api/projects/${pid}/status-report/snapshots/${sn.dataset.snap}`); report = got.report; viewing = got; }
      drawSheet(); drawSnaps();
    }
  });
}
