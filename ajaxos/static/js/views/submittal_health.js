// ============================================================================
// Submittal & RFI Health: which open submittals and RFIs threaten the work.
//
// ELI5: every open submittal and RFI is lined up against the date the work it
// feeds needs it. The risk queue lists the ones in trouble - Critical first,
// soonest first - and says why (rule SRH-1..6, services/submittal_health.py).
// The health index is a quick 0-100 signal. Save a review each week or month
// to build the trend.
//
// The "Data" panel shows the three lists the tool reads - schedule, submittals,
// RFIs - and where each comes from (rule SRH-7): LIVE from its system (Procore,
// P6) when that's connected, otherwise the project's own LIST, filled by a CSV
// import, by another system pushing JSON (PUT .../health/lists/<kind>), or by
// typing rows in. Each list can be switched either way, and "View" opens it to
// add or remove rows. As each API is connected its list moves to live by itself.
// ============================================================================

import { api } from '../core/api.js';
import { date, html, mount, raw, timeAgo, todayIso } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { can, getPref, setPref, state } from '../core/store.js';
import { pageHead, statusPill } from '../shell/page.js';
import { lineChart } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { formModal } from '../ui/form.js';
import { confirmDialog, downloadFile, openDrawer, openModal, toCsv, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const TONE = { Critical: 'crit', 'At risk': 'warn', Watch: 'info', 'Data gap': '' };
const LISTS = { schedule: 'Schedule activities', submittals: 'Submittal log', rfis: 'RFI log' };
const SHORT = { schedule: 'Schedule', submittals: 'Submittals', rfis: 'RFIs' };
// Which system feeds each list live (services/submittal_health.py LIST_SYSTEMS), by connector key.
const SYSTEMS = { schedule: ['p6', 'outbuild'], submittals: ['procore'], rfis: ['procore'] };
const VIA = { csv: 'CSV import', api: 'sent by another system', typed: 'typed in' };
// A column name as people read it, in sentence case ('ball_in_court' -> 'Ball in court', 'activity_id' -> 'Activity ID').
const label = (c) => ({ id: 'ID', activity_id: 'Activity ID', rfi: 'RFI' }[c] || c[0].toUpperCase() + c.slice(1).replaceAll('_', ' '));
// Is this column a date? (Date columns get a date picker in the form and show as dates in the list.)
const isDate = (f) => /(^start$|^finish$|_date$|^required_on_site$|^planned_submit$|^actual_submit$|^need_by$)/.test(f);

/**
 * The Submittal & RFI Health page: open submittals and RFIs ranked by how urgently they threaten the work they feed, with
 * settings, imports, snapshots and trend.
 */
export async function render(ctx) {
  const pid = ctx.project.id;
  const write = can('submittal_health', 'write');
  const saved = getPref('health:params', { lookahead: 42, review_days: 14 });
  const params = { asof: todayIso(), ...saved };
  // Where each list comes from: this person's choice for this project, else the server's default (SRH-7).
  const sourcesKey = `health:sources:${pid}`;
  const picks = { ...getPref(sourcesKey, {}) };
  if (ctx.route.query.source === 'import') Object.assign(picks, { submittals: 'list', rfis: 'list' }); // older links
  let r = await load();
  if (!ctx.isCurrent()) return;

  /** Fetch the health report with the current settings and list sources. */
  async function load() {
    const q = new URLSearchParams({ asof: params.asof, lookahead: params.lookahead, review_days: params.review_days });
    Object.entries(picks).forEach(([k, v]) => { if (v === 'live' || v === 'list') q.set(k, v); });
    return api.get(`/api/projects/${pid}/health?${q}`);
  }

  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`
      ${write ? html`<button class="btn" data-act="import">${raw(icon('upload', 16))}Import CSV</button>` : ''}
      <button class="btn" data-act="export">${raw(icon('download', 16))}Export exceptions</button>
      ${write ? html`<button class="btn btn-primary" data-act="snapshot">${raw(icon('save', 16))}Save review</button>` : ''}` })}
    <div class="toolbar hm-controls">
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
        <section class="panel"><div class="panel-head">${raw(icon('database', 17))}<h3>Data</h3><span class="small muted right">Where each list comes from</span></div><div class="panel-body" data-slot="sources"></div></section>
        <section class="panel"><div class="panel-head">${raw(icon('chart-line', 17))}<h3>Trend</h3><span class="small muted right">Saved reviews</span></div><div data-slot="trend"></div></section>
        <section class="panel"><div class="panel-head">${raw(icon('link', 17))}<h3>Schedule links</h3></div><div class="panel-body" data-slot="quality"></div></section>
      </aside>
    </div></div>`);
  const page = ctx.main.querySelector('.page');

  const sevCol = (x) => statusPill(x.severity, TONE[x.severity] ?? '');
  const table = new DataTable(page.querySelector('[data-slot=queue]'), {
    id: 'health-queue', rowKey: 'rowId', rows: [], searchPlaceholder: 'Search the risk queue', emptyText: 'Nothing is threatening the work in this window.',
    onRowClick: (x) => {
      if (r.sources[x.type === 'RFI' ? 'rfis' : 'submittals'] !== 'live' || !x.ref) return;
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
    drawSources();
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
        ${snaps.slice().reverse().map((s) => html`<tr><td>${date(s.review_date)}${['live', 'ajaxos'].includes(s.data_source) ? '' : html` <span class="muted small" title="${s.data_source}">lists</span>`}<div class="small muted">${s.created_by}</div></td>
          <td class="num strong">${s.health_index ?? '—'}</td><td class="num">${s.critical}</td><td class="num">${s.at_risk}</td>
          <td class="num">${write ? html`<button class="btn btn-ghost btn-icon btn-sm" data-del="${s.id}" aria-label="Remove review">${raw(icon('trash-2', 14))}</button>` : ''}</td></tr>`)}
      </tbody></table></div>` : ''}`);
    if (snaps.length >= 2) {
      lineChart(trendHost.querySelector('[data-chart]'), { labels: snaps.map((s) => date(s.review_date)), height: 150, format: (v) => String(Math.round(v)),
        series: [{ name: 'Health index', color: 'var(--series-1)', values: snaps.map((s) => s.health_index ?? 0) }] });
    }

  }

  /** The Data panel: for each list, Live or List (SRH-7), what that means right now, and a button to open the list. */
  function drawSources() {
    const lists = Object.fromEntries(r.imports.map((i) => [i.kind, i]));
    const liveText = (k) => {
      const modes = SYSTEMS[k].map((c) => [c, state.app.connectors[c]]);
      const up = modes.find(([, m]) => m === 'live') || modes.find(([, m]) => m === 'demo');
      if (!up) return `Turns on when ${SYSTEMS[k].map(sourceName).join(' or ')} is connected`;
      return `${sourceName(up[0])}${up[1] === 'demo' ? ' (demo data)' : ''}`;
    };
    mount(page.querySelector('[data-slot=sources]'), html`${Object.keys(LISTS).map((k) => {
      const src = r.sources[k];
      const l = lists[k];
      return html`<div class="hm-src">
        <div class="row" style="gap:8px"><b class="grow">${SHORT[k]}</b>
          <div class="btn-group" role="group" aria-label="${SHORT[k]} comes from">
            <button class="btn btn-sm" data-src="${k}:live" aria-pressed="${src === 'live'}" ${r.live_available[k] ? '' : html`disabled title="${liveText(k)}"`}>Live</button>
            <button class="btn btn-sm" data-src="${k}:list" aria-pressed="${src === 'list'}">List</button></div>
          <button class="btn btn-ghost btn-sm" data-view="${k}">View</button></div>
        <div class="small muted">${src === 'live' ? liveText(k)
          : l ? html`${l.rows} rows, ${VIA[l.via] || 'imported'}${l.filename ? ` (${l.filename})` : ''}, ${timeAgo(l.imported_at)}`
            : html`Empty: import a CSV, or add rows with View`}</div></div>`;
    })}
    <div class="small muted" style="margin-top:8px">Lists are this project's own copies and never change the Procore or P6 records.${write && r.imports.length ? html` <button class="btn btn-ghost btn-sm" data-act="clear">Clear all lists</button>` : ''}</div>`);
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
    if (src && !src.disabled) {
      const [k, v] = src.dataset.src.split(':');
      picks[k] = v;
      setPref(sourcesKey, { ...picks });
      await refresh();
      return;
    }
    const view = e.target.closest('[data-view]');
    if (view) { listDrawer(ctx, view.dataset.view, write, refresh); return; }
    const del = e.target.closest('[data-del]');
    if (del) {
      if (!(await confirmDialog({ title: 'Remove this saved review?', message: 'The live report is not affected.', confirm: 'Remove', danger: true }))) return;
      await api.del(`/api/projects/${pid}/health/snapshots/${del.dataset.del}`);
      await refresh();
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'snapshot') {
      const s = await api.post(`/api/projects/${pid}/health/snapshots`, { sources: r.sources, asof: params.asof, lookahead: params.lookahead, review_days: params.review_days });
      toast(`Review saved for ${date(s.review_date)} (index ${s.health_index ?? 'N/A'})`, 'ok');
      await refresh();
    } else if (act === 'export') {
      const cols = ['severity', 'rule', 'type', 'id', 'title', 'activity_id', 'activity', 'need_by', 'days_to_need', 'latest_submit', 'owner', 'ball_in_court', 'reason'];
      downloadFile(`${ctx.project.number}_health_exceptions_${params.asof}.csv`, toCsv([cols, ...r.issues.map((x) => cols.map((k) => x[k]))]));
    } else if (act === 'import') {
      importDialog(pid, async (kind) => { picks[kind] = 'list'; setPref(sourcesKey, { ...picks }); await refresh(); });
    } else if (act === 'clear') {
      if (!(await confirmDialog({ title: 'Clear all lists?', message: "Removes this project's own schedule, submittal and RFI lists. Live records and saved reviews stay.", confirm: 'Clear', danger: true }))) return;
      await api.del(`/api/projects/${pid}/health/imports`);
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
      <div class="small muted">Replaces that list for this project only, and switches it to List. Dates as YYYY-MM-DD. Lists never change the live Procore or P6 records.</div>
    </div>`,
    actions: [{ label: 'Cancel' }, {
      label: 'Import', kind: 'primary', icon: 'upload', onClick: async (close, root) => {
        const kind = root.querySelector('[data-kind]').value;
        const file = root.querySelector('[data-file]').files[0];
        if (!file) { toast('Choose a CSV file first.', 'warn'); return false; }
        try {
          const res = await api.post(`/api/projects/${pid}/health/imports/${kind}`, { filename: file.name, text: await file.text() });
          toast(`Imported ${res.rows} rows into ${LISTS[kind].toLowerCase()}.`, 'ok');
          await done(kind);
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

/** A data source's display name, from the connector list the server sent ('p6' -> 'Primavera P6'). */
function sourceName(key) {
  return { procore: 'Procore', p6: 'Primavera P6', outbuild: 'Outbuild' }[key] || key;
}

/**
 * The list drawer: every row of one of the project's lists, with Add row (a form built from the CSV template's columns),
 * a delete button per row, and Download CSV. `changed` redraws the page after an edit.
 */
async function listDrawer(ctx, kind, write, changed) {
  const pid = ctx.project.id;
  let l = await api.get(`/api/projects/${pid}/health/lists/${kind}`);
  const d = openDrawer({ title: LISTS[kind], sub: `${ctx.project.number}: this project's own list`, wide: true,
    actions: html`${write ? html`<button class="btn btn-primary" data-add>${raw(icon('plus', 16))}Add row</button>` : ''}
      <button class="btn" data-csv>${raw(icon('download', 16))}Download CSV</button>` });
  const show = l.columns.slice(0, kind === 'schedule' ? 5 : 7); // the rest are a click away in Columns
  const host = document.createElement('div');
  d.setBody(host);
  const table = new DataTable(host, {
    id: `health-list-${kind}`, rowKey: l.id_field, rows: l.items, searchPlaceholder: `Search ${SHORT[kind].toLowerCase()}`,
    emptyText: 'No rows yet. Import a CSV, add rows here, or have another system send them.',
    columns: [...l.columns.map((c) => ({ key: c, label: label(c), hidden: !show.includes(c), render: isDate(c) ? (x) => (x[c] ? date(x[c]) : '') : undefined })),
      ...(write ? [{ key: '_del', label: '', render: (x) => html`<button class="btn btn-ghost btn-icon btn-sm" data-del-row="${x[l.id_field]}" aria-label="Delete ${x[l.id_field]}">${raw(icon('trash-2', 14))}</button>` }] : [])],
  });
  const reload = async () => { l = await api.get(`/api/projects/${pid}/health/lists/${kind}`); table.setRows(l.items); await changed(); };
  d.root.addEventListener('click', async (e) => {
    if (e.target.closest('[data-csv]')) { downloadFile(`${ctx.project.number}_${kind}.csv`, toCsv([l.columns, ...l.items.map((x) => l.columns.map((c) => x[c]))])); return; }
    if (e.target.closest('[data-add]')) {
      formModal({
        title: `Add to ${LISTS[kind].toLowerCase()}`, submitLabel: 'Add row', wide: true,
        fields: l.columns.map((c) => ({ name: c, label: label(c), required: c === l.id_field, type: isDate(c) ? 'date' : /_days$/.test(c) ? 'number' : 'text' })),
        onSubmit: async (v) => { await api.post(`/api/projects/${pid}/health/lists/${kind}/rows`, { row: v }); toast('Row added', 'ok'); await reload(); },
      });
      return;
    }
    const del = e.target.closest('[data-del-row]');
    if (del) {
      if (!(await confirmDialog({ title: `Delete ${del.dataset.delRow}?`, message: 'Removes this row from the list.', confirm: 'Delete', danger: true }))) return;
      try { await api.del(`/api/projects/${pid}/health/lists/${kind}/rows/${encodeURIComponent(del.dataset.delRow)}`); await reload(); } catch (err) { toast(err.message, 'crit'); }
    }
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
      <div class="small" style="margin-top:12px"><b>SRH-7, where the data comes from.</b> Each list (schedule, submittals, RFIs) is read live from its system when that system is connected; otherwise from this project's own list (a CSV import, rows another system sends, or rows typed in). Switch either way in the Data panel.</div>
      <div class="small" style="margin-top:12px"><b>Health index</b> = 100 − 100 × (critical + ½ at risk + ¼ data gaps) ÷ open items. An early-warning signal, not a CPM or contract-compliance rating.</div>
      <div class="small muted" style="margin-top:12px"><b>Cadence.</b> Weekly PM/PE check: refresh, review the look-ahead, give every Critical item a dated recovery action. Every two weeks: confirm approvals, release and delivery dates. Monthly IOR: save a review and document unresolved impacts. Escalate critical-path blocks at once, and past-due items with no owner within 24 hours.</div>`,
  });
}
