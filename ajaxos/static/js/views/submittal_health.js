// ============================================================================
// Submittal & RFI Health: which open submittals and RFIs threaten the work.
//
// ELI5: every open submittal and RFI is lined up against the date the work it
// feeds needs it. The risk queue lists the ones in trouble - Critical first,
// soonest first - and says why (rule SRH-1..6, services/submittal_health.py).
// The health index is a quick 0-100 signal. Save a review each week or month
// to build the trend. "Import CSV" loads a job's own exports to test them
// (kept apart from the live Procore / P6 records).
// ============================================================================

import { api } from '../core/api.js';
import { date, html, mount, raw, timeAgo, todayIso } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { can, getPref, setPref } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { lineChart } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { confirmDialog, downloadFile, openModal, toCsv, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const TONE = { Critical: 'crit', 'At risk': 'warn', Watch: 'info', 'Data gap': '' };
const LISTS = { schedule: 'Schedule activities', submittals: 'Submittal log', rfis: 'RFI log' };

/**
 * The Submittal & RFI Health page: open submittals and RFIs ranked by how urgently they threaten the work they feed, with
 * settings, imports, snapshots and trend.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('submittal_health', 'write');
  const saved = getPref('health:params', { lookahead: 42, review_days: 14 });
  const params = { source: ctx.route.query.source === 'import' ? 'import' : 'ajaxos', asof: todayIso(), ...saved };
  let r = await load();
  if (!ctx.isCurrent()) return;

  /** Fetch the health report with the current settings. */
  async function load() {
    const q = new URLSearchParams({ source: params.source, asof: params.asof, lookahead: params.lookahead, review_days: params.review_days });
    return api.get(`/api/projects/${pid}/health?${q}`);
  }

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      ${write ? html`<button class="btn" data-act="import">${raw(icon('upload', 16))}Import CSV</button>` : ''}
      <button class="btn" data-act="export">${raw(icon('download', 16))}Export exceptions</button>
      ${write ? html`<button class="btn btn-primary" data-act="snapshot">${raw(icon('save', 16))}Save review</button>` : ''}` })}
    <div class="toolbar hm-controls">
      <div class="btn-group" role="group" aria-label="Data source" data-slot="source"></div>
      <label class="hm-field">Review date <input type="date" class="input input-sm" data-p="asof" value="${params.asof}"></label>
      <label class="hm-field">Look-ahead <input type="number" class="input input-sm" data-p="lookahead" min="1" max="365" value="${params.lookahead}"> days</label>
      <label class="hm-field">Review allowance <input type="number" class="input input-sm" data-p="review_days" min="0" max="180" value="${params.review_days}"> days</label>
      <button class="btn btn-ghost btn-sm right" data-act="rules">${raw(icon('circle-help', 15))}How it's scored</button>
    </div>
    <section class="panel kpi-strip" data-slot="kpis"></section>
    <div class="split hm-split">
      <section class="panel"><div class="panel-head">${raw(icon('triangle-alert', 17))}<h3>Risk queue</h3><span class="pill plain" data-slot="count"></span></div>
        <div data-slot="queue"></div></section>
      <aside class="col" style="gap:14px">
        <section class="panel"><div class="panel-head">${raw(icon('chart-line', 17))}<h3>Trend</h3><span class="small muted right">Saved reviews</span></div><div data-slot="trend"></div></section>
        <section class="panel"><div class="panel-head">${raw(icon('link', 17))}<h3>Schedule links</h3></div><div class="panel-body" data-slot="quality"></div></section>
        <section class="panel" data-slot="imports"></section>
      </aside>
    </div></div>`);
  const page = ctx.main.querySelector('.page');

  const sevCol = (x) => statusPill(x.severity, TONE[x.severity] ?? '');
  const table = new DataTable(page.querySelector('[data-slot=queue]'), {
    id: 'health-queue', rowKey: 'rowId', rows: [], searchPlaceholder: 'Search the risk queue', emptyText: 'Nothing is threatening the work in this window.',
    onRowClick: (x) => {
      if (params.source !== 'ajaxos' || !x.ref) return;
      location.hash = projectLink(pid, x.type === 'RFI' ? 'rfis' : 'submittals', { open: x.ref });
    },
    columns: [
      { key: 'severity', label: 'Risk', filter: true, group: true, render: sevCol },
      { key: 'id', label: 'ID', render: (x) => html`<span class="link-cell">${x.id}</span>` },
      { key: 'title', label: 'Item' },
      { key: 'reason', label: 'Why', render: (x) => html`<span class="small">${x.reason}</span> <span class="muted small">${x.rule}</span>` },
      { key: 'need_by', label: 'Need by', render: (x) => (x.need_by ? date(x.need_by) : html`<span class="muted">Missing</span>`) },
      { key: 'days_to_need', label: 'Days left', num: true, render: (x) => html`<span class="${x.days_to_need !== null && x.days_to_need < 0 ? 't-crit strong' : ''}">${x.days_to_need ?? '—'}</span>` },
      { key: 'owner', label: 'Ball in court', filter: true, value: (x) => x.ball_in_court || x.owner || 'Unassigned' },
      { key: 'activity', label: 'Feeds', render: (x) => html`${x.activity_id ? html`<span class="muted small">${x.activity_id}</span> ` : ''}${x.activity}${x.activity_critical ? html` <span class="pill pill-crit plain">CP</span>` : ''}` },
      { key: 'type', label: 'Type', filter: true, group: true, hidden: true },
      { key: 'responsible', label: 'Responsible', hidden: true, filter: true, value: (x) => x.owner },
      { key: 'latest_submit', label: 'Latest safe submit', hidden: true, render: (x) => date(x.latest_submit) },
      { key: 'rule', label: 'Rule', hidden: true, filter: true },
    ],
  });

  /** Draw the health score, counts, the issue list and the trend. */
  function draw() {
    const c = r.counts;
    const idx = r.health_index;
    const tone = idx === null ? '' : idx >= 80 ? 't-ok' : idx >= 60 ? 't-warn' : 't-crit';
    mount(page.querySelector('[data-slot=source]'), html`
      <button class="btn btn-sm" data-src="ajaxos" aria-pressed="${params.source === 'ajaxos'}">Live records</button>
      <button class="btn btn-sm" data-src="import" aria-pressed="${params.source === 'import'}" ${r.imports.length ? '' : 'disabled title="Import a CSV first"'}>Imported files</button>`);
    mount(page.querySelector('[data-slot=kpis]'), html`
      <div class="kpi"><span class="kpi-label">Health index</span><span class="kpi-value ${tone}">${idx ?? 'N/A'}<small class="muted" style="font-size:15px">${idx === null ? '' : ' / 100'}</small></span><span class="kpi-sub">early-warning score</span></div>
      <div class="kpi"><span class="kpi-label">Critical</span><span class="kpi-value ${c.Critical ? 't-crit' : ''}">${c.Critical}</span><span class="kpi-sub">need date or latest submit missed</span></div>
      <div class="kpi"><span class="kpi-label">At risk</span><span class="kpi-value ${c['At risk'] ? 't-warn' : ''}">${c['At risk']}</span><span class="kpi-sub">needed within 14 days or overdue reply</span></div>
      <div class="kpi"><span class="kpi-label">Watch</span><span class="kpi-value">${c.Watch}</span><span class="kpi-sub">open within ${r.lookahead_days} days</span></div>
      <div class="kpi"><span class="kpi-label">Data gaps</span><span class="kpi-value">${c['Data gap']}</span><span class="kpi-sub">no schedule link or date</span></div>
      <div class="kpi"><span class="kpi-label">Open submittals</span><span class="kpi-value">${r.open_submittals}</span><span class="kpi-sub">of ${r.total_submittals}</span></div>
      <div class="kpi"><span class="kpi-label">Open RFIs</span><span class="kpi-value">${r.open_rfis}</span><span class="kpi-sub">of ${r.total_rfis}</span></div>`);
    page.querySelector('[data-slot=count]').textContent = `${r.issues.length} exceptions`;
    table.setRows(r.issues.map((x, i) => ({ ...x, rowId: i })));

    const q = r.quality;
    mount(page.querySelector('[data-slot=quality]'), html`
      <div class="kv-row"><span class="muted">Items linked to an activity</span><b>${q.linked} / ${q.total}${q.linked_pct === null ? '' : ` (${q.linked_pct}%)`}</b></div>
      <div class="kv-row"><span class="muted">Schedule activities</span><b>${q.activities}</b></div>
      <div class="kv-row"><span class="muted">On the critical path</span><b>${q.critical_activities}</b></div>
      <div class="small muted" style="margin-top:8px">Urgency follows need-by dates; the critical path is shown for reference.</div>`);

    const snaps = r.snapshots;
    const trendHost = page.querySelector('[data-slot=trend]');
    mount(trendHost, html`${snaps.length >= 2 ? html`<div class="panel-body" data-chart></div>` : html`<div class="small muted panel-body">Save a review each week (or at the monthly IOR) to build the trend.</div>`}
      ${snaps.length ? html`<div style="overflow:auto;max-height:260px"><table class="dt"><thead><tr><th>Review</th><th class="num">Index</th><th class="num">Critical</th><th class="num">At risk</th><th></th></tr></thead><tbody>
        ${snaps.slice().reverse().map((s) => html`<tr><td>${date(s.review_date)}${s.data_source === 'import' ? html` <span class="muted small">CSV</span>` : ''}<div class="small muted">${s.created_by}</div></td>
          <td class="num strong">${s.health_index ?? '—'}</td><td class="num">${s.critical}</td><td class="num">${s.at_risk}</td>
          <td class="num">${write ? html`<button class="btn btn-ghost btn-icon btn-sm" data-del="${s.id}" aria-label="Remove review">${raw(icon('trash-2', 14))}</button>` : ''}</td></tr>`)}
      </tbody></table></div>` : ''}`);
    if (snaps.length >= 2) {
      lineChart(trendHost.querySelector('[data-chart]'), { labels: snaps.map((s) => date(s.review_date)), height: 150, format: (v) => String(Math.round(v)),
        series: [{ name: 'Health index', color: 'var(--series-1)', values: snaps.map((s) => s.health_index ?? 0) }] });
    }

    const imp = page.querySelector('[data-slot=imports]');
    imp.hidden = !r.imports.length;
    mount(imp, html`<div class="panel-head">${raw(icon('upload', 17))}<h3>Imported files</h3>
        ${write ? html`<button class="btn btn-ghost btn-sm right" data-act="clear">Clear</button>` : ''}</div>
      <div class="panel-body">${r.imports.map((i) => html`<div class="kv-row"><span class="muted">${LISTS[i.kind]}</span><b>${i.rows} rows</b></div>
        <div class="small muted" style="margin:-2px 0 6px">${i.filename || 'CSV'} · ${i.imported_by} · ${timeAgo(i.imported_at)}</div>`)}
        <div class="small muted">Kept apart from the live Procore and P6 records.${r.imports.some((i) => i.kind === 'schedule') ? '' : ' With no imported schedule, items link to the live P6 schedule by activity ID.'}</div></div>`);
  }
  draw();

  const refresh = async () => { r = await load(); if (ctx.isCurrent()) draw(); };

  page.addEventListener('change', async (e) => {
    const inp = e.target.closest('[data-p]');
    if (!inp) return;
    const k = inp.dataset.p;
    if (k === 'asof') { if (!inp.value) return; params.asof = inp.value; } else {
      const v = Number(inp.value);
      const [lo, hi] = k === 'lookahead' ? [1, 365] : [0, 180];
      if (!Number.isInteger(v) || v < lo || v > hi) { toast(`Enter a whole number from ${lo} to ${hi}.`, 'warn'); inp.value = params[k]; return; }
      params[k] = v;
      setPref('health:params', { lookahead: params.lookahead, review_days: params.review_days });
    }
    await refresh();
  });

  page.addEventListener('click', async (e) => {
    const src = e.target.closest('[data-src]');
    if (src && !src.disabled) { params.source = src.dataset.src; setQuery({ source: params.source === 'import' ? 'import' : null }); await refresh(); return; }
    const del = e.target.closest('[data-del]');
    if (del) {
      if (!(await confirmDialog({ title: 'Remove this saved review?', message: 'The live report is not affected.', confirm: 'Remove', danger: true }))) return;
      await api.del(`/api/projects/${pid}/health/snapshots/${del.dataset.del}`);
      await refresh();
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'snapshot') {
      const s = await api.post(`/api/projects/${pid}/health/snapshots`, { source: params.source, asof: params.asof, lookahead: params.lookahead, review_days: params.review_days });
      toast(`Review saved for ${date(s.review_date)} (index ${s.health_index ?? 'N/A'})`, 'ok');
      await refresh();
    } else if (act === 'export') {
      const cols = ['severity', 'rule', 'type', 'id', 'title', 'activity_id', 'activity', 'need_by', 'days_to_need', 'latest_submit', 'owner', 'ball_in_court', 'reason'];
      downloadFile(`${ctx.project.number}_health_exceptions_${params.asof}.csv`, toCsv([cols, ...r.issues.map((x) => cols.map((k) => x[k]))]));
    } else if (act === 'import') {
      importDialog(pid, async () => { params.source = 'import'; setQuery({ source: 'import' }); await refresh(); });
    } else if (act === 'clear') {
      if (!(await confirmDialog({ title: 'Clear imported files?', message: 'Removes the imported CSV lists for this project. Live records and saved reviews stay.', confirm: 'Clear', danger: true }))) return;
      await api.del(`/api/projects/${pid}/health/imports`);
      params.source = 'ajaxos';
      setQuery({ source: null });
      await refresh();
    } else if (act === 'rules') {
      rulesDialog();
    }
  });
}

/** The Import dialog: download a CSV template, then load a Procore export instead of AjaxOS's own data. */
async function importDialog(pid, done) {
  const t = await api.get(`/api/projects/${pid}/health/templates`);
  const m = openModal({
    title: 'Import a CSV export',
    body: html`<div class="col" style="gap:12px">
      <label class="field"><span class="label">List</span><select class="select" data-kind>${Object.entries(LISTS).map(([k, v]) => html`<option value="${k}">${v}</option>`)}</select></label>
      <label class="field"><span class="label">CSV file</span><input type="file" class="input" accept=".csv,text/csv" data-file></label>
      <div class="small muted" data-cols></div>
      <div class="row" style="gap:6px;flex-wrap:wrap">${Object.keys(LISTS).map((k) => html`<button class="btn btn-sm" data-tpl="${k}">${raw(icon('download', 14))}${LISTS[k]} template</button>`)}</div>
      <div class="small muted">Replaces that list for this project only. Dates as YYYY-MM-DD. Imported lists never change the live Procore or P6 records.</div>
    </div>`,
    actions: [{ label: 'Cancel' }, {
      label: 'Import', kind: 'primary', icon: 'upload', onClick: async (close, root) => {
        const kind = root.querySelector('[data-kind]').value;
        const file = root.querySelector('[data-file]').files[0];
        if (!file) { toast('Choose a CSV file first.', 'warn'); return false; }
        try {
          const res = await api.post(`/api/projects/${pid}/health/imports/${kind}`, { filename: file.name, text: await file.text() });
          toast(`Imported ${res.rows} rows into ${LISTS[kind].toLowerCase()}.`, 'ok');
          await done();
        } catch (err) { toast(err.message, 'crit', 7000); return false; }
        return true;
      },
    }],
  });
  const showCols = () => { const k = m.root.querySelector('[data-kind]').value; mount(m.root.querySelector('[data-cols]'), html`Columns: <code class="env">${t.fields[k].join(', ')}</code> (<b>${t.id_field[k]}</b> required)`); };
  showCols();
  m.root.querySelector('[data-kind]').addEventListener('change', showCols);
  m.root.addEventListener('click', (e) => {
    const b = e.target.closest('[data-tpl]');
    if (b) downloadFile(`${b.dataset.tpl}_template.csv`, toCsv([t.fields[b.dataset.tpl]]));
  });
}

/** The 'How it's scored' dialog: each rule (SRH-1..6) with its severity in plain words. */
function rulesDialog() {
  const rule = (id, sev, text) => html`<div class="check-row">${statusPill(sev, TONE[sev] ?? '')}<div><b class="small">${id}</b> <span class="small">${text}</span></div></div>`;
  openModal({
    title: "How it's scored", wide: true,
    body: html`<div class="small muted" style="margin-bottom:8px">Each open item gets the first rule that matches. Calendar days. Need-by = the date given, or the linked activity's start.</div>
      ${rule('SRH-1', 'Data gap', 'No schedule link or need-by date. Never assumed fine.')}
      ${rule('SRH-2', 'Critical', 'Need-by date has passed and it is still open.')}
      ${rule('SRH-3', 'Critical', 'Submittal not sent, and the latest safe date has passed: need-by minus lead time, review allowance and prep time.')}
      ${rule('SRH-4', 'At risk', 'Submittal with the reviewer longer than the review allowance.')}
      ${rule('SRH-5', 'At risk', 'RFI past its response due date.')}
      ${rule('SRH-6', 'Watch', 'Open and needed within the look-ahead (At risk when within 14 days).')}
      <div class="small" style="margin-top:12px"><b>Health index</b> = 100 − 100 × (critical + ½ at risk + ¼ data gaps) ÷ open items. An early-warning signal, not a CPM or contract-compliance rating.</div>
      <div class="small muted" style="margin-top:12px"><b>Cadence.</b> Weekly PM/PE check: refresh, review the look-ahead, give every Critical item a dated recovery action. Every two weeks: confirm approvals, release and delivery dates. Monthly IOR: save a review and document unresolved impacts. Escalate critical-path blocks at once, and past-due items with no owner within 24 hours.</div>`,
  });
}
