// ============================================================================
// Underbilling: the month-end Adjusted Underbillings schedule, from CMiC.
//
// ELI5: "underbilled" means a job has cost more than we've billed the owner -
// we're carrying it on our own money. Each month CMiC's UNDERBILLING_CASHPOSITION
// export lists every job; this page builds the CFO's schedule from it with the
// BGI rules (services/underbilling_report.py): who's underbilled, by section,
// what changed since last month (from last month's stored export), and a data
// check that re-does every formula instead of trusting the file. Click a job to
// see each formula worked out and its AP split by category.
// Finance loads the month's export (.xlsx / .csv, or straight from BigQuery)
// and can download the whole report as Excel.
// ============================================================================

import { api } from '../core/api.js';
import { dateLong, html, money, money2, mount, pct, raw, timeAgo } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { pageHead } from '../shell/page.js';
import { sparkline } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { confirmDialog, downloadFile, fileToBase64, fromBase64, openDrawer, openModal, printPage, toast } from '../ui/overlay.js';

const SOURCE = { upload: 'File upload', bigquery: 'BigQuery', demo: 'Demo data' };
const usd = (dollars) => money(dollars * 100); // the schedule is in whole dollars, like the printed one

export async function render(ctx) {
  let asOf = ctx.route.query.as_of || '';
  let data = await api.get(`/api/company/underbilling${asOf ? `?as_of=${asOf}` : ''}`);
  if (!ctx.isCurrent()) return;

  const draw = () => {
    const r = data.report;
    const head = pageHead(ctx, {
      title: 'Underbilling', crumbs: [['Ajax Building Company', '#/portfolio']],
      sub: 'Month-end Adjusted Underbillings, built from CMiC with the BGI rules. Every figure is a fixed formula; nothing is estimated.',
      actions: html`
        ${data.months.length ? html`<select class="select" data-act="month" style="width:auto" aria-label="Month-end">${data.months.slice().reverse().map((m) => html`<option value="${m}" ${m === data.as_of ? 'selected' : ''}>${dateLong(m)}</option>`)}</select>` : ''}
        ${data.can_load ? html`<button class="btn" data-act="load">${raw(icon('upload', 16))}Load CMiC export</button>
          <button class="btn" data-act="bigquery" ${data.bigquery.configured ? '' : `title="BigQuery isn't set up on this server yet"`}>${raw(icon('database', 16))}From BigQuery</button>` : ''}
        ${r ? html`<button class="btn" data-act="excel">${raw(icon('download', 16))}Excel</button>
          <button class="btn btn-ghost btn-icon" data-act="print" aria-label="Print" title="Print">${raw(icon('printer', 16))}</button>` : ''}`,
    });
    if (!r) {
      mount(ctx.main, html`<div class="page">${head}<section class="panel"><div class="empty">${raw(icon('scale', 28))}
        <b>No CMiC month-end export loaded yet.</b><div class="small">Load the UNDERBILLING_CASHPOSITION export (the same file BGI reads), or read it from BigQuery once it's connected.</div></div></section></div>`);
      return;
    }
    const cur = r.cur;
    const two = r.periods.length > 1;
    const total = r.total[cur];
    const change = two ? total - r.total[r.prev] : null;
    const checks = r.checks || [];
    const passed = checks.filter((c) => !c.failed).length;
    const listed = r.sections.flatMap((s) => s.lines).filter((l) => l.type === 'job' && l.current > 0);
    const small = r.sections.find((s) => s.id === 'SMALL')?.lines[0];
    const src = r.source;

    const row = (l) => html`<tr data-job="${l.type === 'job' ? l.code : ''}" class="${l.type === 'small' ? 'ub-small' : ''}">
      <td class="num muted">${l.rank ?? ''}</td>
      <td>${l.type === 'job' ? html`<b>${l.code}</b>` : ''}</td>
      <td>${l.name}${l.is_new ? html` <span class="pill pill-info plain">New</span>` : ''}${l.is_cleared ? html` <span class="pill pill-ok plain">Cleared</span>` : ''}
        ${l.excel_agrees === false ? html` <span class="pill pill-crit plain" title="CMiC says ${usd(Math.round(l.excel_under_dollars))}">CMiC differs</span>` : ''}
        ${l.section_ok === false ? html` <span class="pill pill-warn plain" title="Start date puts it in the other section (S4)">Section?</span>` : ''}
        ${l.excel && l.excel.failed.length ? html` <span class="pill pill-warn plain" title="Checks not met: ${l.excel.failed.join(', ')}">${l.excel.failed.join(' ')}</span>` : ''}
        ${l.px ? html`<div class="small muted">${l.px}</div>` : ''}</td>
      ${two ? html`<td class="num">${l.previous === null ? '—' : usd(l.previous)}</td>` : ''}
      <td class="num strong">${usd(l.current)}</td>
      ${two ? html`<td class="num ${l.change > 0 ? 't-crit' : l.change < 0 ? 't-ok' : ''}">${l.change === null ? '—' : `${l.change > 0 ? '+' : ''}${usd(l.change)}`}</td>` : ''}
      <td class="num muted">${l.current > 0 ? pct(l.share * 100, 1) : ''}</td></tr>`;
    const cols = 5 + (two ? 2 : 0);

    mount(ctx.main, html`<div class="page">${head}
      <div class="ub-source small">
        <span>${raw(icon('database', 14))} <b>${src.filename || 'CMiC export'}</b> <span class="pill ${src.source === 'demo' ? 'pill-warn' : 'pill-ok'} plain">${SOURCE[src.source] || src.source}</span>
          ${src.jobs} jobs, loaded ${timeAgo(src.loaded_at)} by ${src.loaded_by}</span>
        ${r.issued ? html`<span>${raw(icon('file-check', 14))} Checked against the issued schedule <b>${r.issued.filename}</b>
            ${data.can_load ? html`<button class="btn btn-ghost btn-sm" data-act="unissue">Remove</button>` : ''}</span>`
          : r.prior ? html`<span>${raw(icon('history', 14))} Last month from the ${dateLong(r.prior.as_of)} export</span>`
          : html`<span class="muted">No earlier month loaded, so no change column yet.</span>`}
        ${data.can_load && !r.issued ? html`<button class="btn btn-ghost btn-sm" data-act="issued">${raw(icon('file-check', 14))}Check an issued schedule</button>` : ''}
      </div>
      ${r.export_stale ? html`<div class="callout warn">${raw(icon('triangle-alert', 18))}<div class="small">The CMiC export's data date (${dateLong(r.export_as_of)}) is before the schedule's report date.</div></div>` : ''}
      <section class="panel kpi-strip">
        <div class="kpi"><span class="kpi-label">Underbilled, ${dateLong(r.as_of)}</span><span class="kpi-value">${usd(total)}</span>
          <span class="kpi-sub ${change > 0 ? 't-crit' : change < 0 ? 't-ok' : ''}">${change === null ? 'first month loaded' : `${change > 0 ? '+' : ''}${usd(change)} since last month`}</span></div>
        <div class="kpi"><span class="kpi-label">Jobs listed</span><span class="kpi-value">${listed.length}</span><span class="kpi-sub">of ${r.jobs_total} in the export</span></div>
        <div class="kpi"><span class="kpi-label">Small jobs line</span><span class="kpi-value">${small ? usd(small.current) : '—'}</span><span class="kpi-sub">under $10,000 each (S2)</span></div>
        <div class="kpi"><span class="kpi-label">Largest</span><span class="kpi-value">${listed[0] ? usd(Math.max(...listed.map((l) => l.current))) : '—'}</span><span class="kpi-sub">${listed.length ? listed.reduce((a, b) => (b.current > a.current ? b : a)).name : ''}</span></div>
        <div class="kpi"><span class="kpi-label">Data checks</span><span class="kpi-value ${passed < checks.length ? 't-warn' : 't-ok'}">${passed}/${checks.length}</span><span class="kpi-sub">rules that held on every row</span></div>
      </section>
      <div class="split ub-split">
        <section class="panel">
          <div class="panel-head"><h3>Adjusted underbillings</h3>${r.total_ok ? '' : html`<span class="pill pill-crit plain">Total doesn't add up (S3)</span>`}<span class="right kpi-value" style="font-size:22px">${usd(total)}</span></div>
          <div style="overflow:auto"><table class="dt ub"><thead><tr><th class="num">Rank</th><th>Job</th><th>Name / project executive</th>
            ${two ? html`<th class="num">${dateLong(r.periods[r.prev])}</th>` : ''}<th class="num">${dateLong(r.as_of)}</th>${two ? html`<th class="num">Change</th>` : ''}<th class="num">Share</th></tr></thead>
            ${r.sections.map((s) => html`<tbody>
              <tr class="ub-sec"><td colspan="${cols}">${s.title} <span class="muted">(${s.lines.length})</span></td></tr>
              ${s.lines.map(row)}
              <tr class="ub-sub"><td colspan="3">Subtotal${s.sums_ok ? '' : html` <span class="pill pill-crit plain" title="Printed subtotal differs from its lines by more than $${s.tolerance}">doesn't add up</span>`}</td>
                ${two ? html`<td class="num">${usd(s.subtotal[r.prev])}</td>` : ''}<td class="num">${usd(s.subtotal[cur])}</td>${two ? html`<td class="num">${usd(s.subtotal[cur] - s.subtotal[r.prev])}</td>` : ''}<td></td></tr>
            </tbody>`)}
            <tfoot><tr><td colspan="3">Total</td>${two ? html`<td class="num">${usd(r.total[r.prev])}</td>` : ''}<td class="num">${usd(total)}</td>${two ? html`<td class="num">${change > 0 ? '+' : ''}${usd(change)}</td>` : ''}<td></td></tr></tfoot></table></div>
        </section>
        <aside class="col" style="gap:14px">
          <section class="panel"><div class="panel-head">${raw(icon('shield-check', 17))}<h3>Data check</h3><span class="small muted right">${r.jobs_total} rows</span></div>
            <div class="w-list">${checks.map((c) => html`<div class="check-row ${c.failed ? (c.kind === 'math' || c.kind === 'match' ? 'fail' : 'warn') : 'pass'}">${raw(icon(c.failed ? (c.kind === 'plausible' ? 'triangle-alert' : 'circle-x') : 'circle-check', 16))}
              <div class="grow"><div><b class="small">${c.id}</b> ${c.title}</div>
                <div class="small muted">${c.failed ? html`${c.failed} of ${c.total} rows: ${c.examples.map((x) => html`<a href="#" data-open="${x}">${x}</a> `)}` : `Held on all ${c.total} rows.`}</div></div></div>`)}</div></section>
          ${r.export_problems.length ? html`<div class="callout warn">${raw(icon('triangle-alert', 17))}<div class="small">${r.export_problems.slice(0, 4).join(' ')}</div></div>` : ''}
          <div class="callout"><span>${raw(icon('info', 17))}</span><div class="small">E1 underbilled = cost to date − billed to date. Jobs under $10,000 roll into one line (S2); a start date after the month-end puts a job under "not started" (S4). Rules match BGI's docs/RULES.md.</div></div>
          ${data.loads?.length ? html`<section class="panel"><div class="panel-head">${raw(icon('history', 17))}<h3>Loads</h3></div><div class="w-list">${data.loads.slice(0, 6).map((x) => html`<div class="w-row">
            <div class="w-main"><b>${dateLong(x.as_of)} · ${SOURCE[x.source] || x.source}</b><small>${x.filename} · ${x.loaded_by}${x.active ? '' : ' · replaced'}</small></div>
            <div class="w-side small muted">${timeAgo(x.loaded_at)}</div></div>`)}</div></section>` : ''}
        </aside></div></div>`);

    const page = ctx.main.querySelector('.page');
    page.querySelector('[data-act=month]')?.addEventListener('change', async (e) => { asOf = e.target.value; data = await api.get(`/api/company/underbilling?as_of=${asOf}`); draw(); });
    page.addEventListener('click', async (e) => {
      const open = e.target.closest('[data-open]');
      if (open) { e.preventDefault(); showJob(open.dataset.open, data.as_of); return; }
      const tr = e.target.closest('tr[data-job]');
      if (tr && tr.dataset.job) { showJob(tr.dataset.job, data.as_of); return; }
      const act = e.target.closest('[data-act]')?.dataset.act;
      if (act === 'print') printPage();
      else if (act === 'excel') {
        const f = await api.get(`/api/company/underbilling/workbook?as_of=${data.as_of}`);
        downloadFile(f.filename, fromBase64(f.content_base64), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
      } else if (act === 'load') loadDialog(reload);
      else if (act === 'bigquery') {
        if (!data.bigquery.configured) { toast(`BigQuery isn't set up on this server yet. Load the export file instead (docs/BIGQUERY.md).`, 'warn', 6000); return; }
        try { const l = await api.post('/api/company/underbilling/refresh'); toast(`Read ${l.jobs} jobs for ${dateLong(l.as_of)} from BigQuery.`, 'ok', 5000); asOf = l.as_of; await reload(); } catch (err) { toast(err.message, 'crit', 8000); }
      } else if (act === 'issued') issuedDialog(reload);
      else if (act === 'unissue') {
        if (!(await confirmDialog({ title: 'Stop checking against the issued schedule?', message: 'The schedule goes back to being built from the CMiC exports.', confirm: 'Remove' }))) return;
        await api.del(`/api/company/underbilling/schedules/${data.as_of}`);
        await reload();
      }
    });
  };
  const reload = async (month) => {
    if (month) asOf = month;
    data = await api.get(`/api/company/underbilling${asOf ? `?as_of=${asOf}` : ''}`);
    if (ctx.isCurrent()) draw();
  };
  draw();
}

function loadDialog(done) {
  openModal({
    title: 'Load a CMiC month-end export',
    body: html`<div class="col" style="gap:12px">
      <label class="field"><span class="label">UNDERBILLING_CASHPOSITION export (.xlsx or .csv)</span><input type="file" class="input" accept=".xlsx,.csv" data-file></label>
      <label class="field"><span class="label">Month-end <span class="muted">(only if the file has no AP calculation date)</span></span><input type="date" class="input" data-asof></label>
      <div class="small muted">The same file BGI reads. Loading a month again replaces that month; earlier loads stay listed.
        Jobs whose CMiC job code matches an AjaxOS project also update that project's Billing &amp; Cash.</div></div>`,
    actions: [{ label: 'Cancel' }, {
      label: 'Load', kind: 'primary', icon: 'upload', onClick: async (close, root) => {
        const file = root.querySelector('[data-file]').files[0];
        if (!file) { toast('Choose the export file first.', 'warn'); return false; }
        const asOf = root.querySelector('[data-asof]').value || null;
        try {
          const l = await api.post('/api/company/underbilling/exports', { filename: file.name, content_base64: await fileToBase64(file), as_of: asOf });
          toast(`Loaded ${l.jobs} jobs for ${dateLong(l.as_of)}.${l.problems.length ? ` ${l.problems.length} rows need a look.` : ''}`, 'ok', 6000);
          await done(l.as_of);
        } catch (err) { toast(err.message, 'crit', 8000); return false; }
        return true;
      },
    }],
  });
}

function issuedDialog(done) {
  openModal({
    title: 'Check an issued schedule against CMiC',
    body: html`<div class="col" style="gap:12px">
      <label class="field"><span class="label">Adjusted Underbillings schedule (.csv)</span><input type="file" class="input" accept=".csv" data-file></label>
      <div class="small muted">BGI's schedule layout: <code class="env">row_type, section, job_code, job_name, area_manager, project_executive, underbilling_YYYY-MM-DD…</code>.
        Its last month-end must have a CMiC export loaded. Checks X0 (every job is in CMiC), X1 (amounts agree within $1), S3 (subtotals add up) and S4 (sections).</div></div>`,
    actions: [{ label: 'Cancel' }, {
      label: 'Check it', kind: 'primary', onClick: async (close, root) => {
        const file = root.querySelector('[data-file]').files[0];
        if (!file) { toast('Choose the schedule file first.', 'warn'); return false; }
        try { const s = await api.post('/api/company/underbilling/schedules', { filename: file.name, text: await file.text() }); await done(s.as_of); } catch (err) { toast(err.message, 'crit', 8000); return false; }
        return true;
      },
    }],
  });
}

async function showJob(code, asOf) {
  const dr = openDrawer({ title: `Job ${code}`, wide: true, body: html`<div class="empty small">Loading…</div>` });
  let d;
  try { d = await api.get(`/api/company/underbilling/jobs/${encodeURIComponent(code)}?as_of=${asOf}`); } catch (err) { dr.setBody(html`<div class="callout crit">${err.message}</div>`); return; }
  const j = d.job;
  const hist = d.history.map((h) => h.under);
  dr.root.querySelector('.drawer-head h2').textContent = `${j.code} ${j.name}`;
  dr.setBody(html`
    <div class="row small" style="gap:14px;flex-wrap:wrap">${j.px ? html`<span>PX <b>${j.px}</b></span>` : ''}<span>BU <b>${j.bu || '—'}</b></span>
      <span>Start <b>${j.start_date ? dateLong(j.start_date) : '—'}</b></span><span>Contract <b>${money(j.contract)}</b></span>
      ${d.project_id ? html`<a href="${projectLink(d.project_id, 'billing')}">Open in AjaxOS ${raw(icon('chevron-right', 12))}</a>` : ''}</div>
    ${hist.length > 1 ? html`<div class="row small muted" style="gap:10px">Underbilled by month ${raw(sparkline(hist, { width: 160, height: 30 }))}
      ${d.history.map((h) => html`<span>${dateLong(h.as_of)}: <b>${money(h.under)}</b></span>`)}</div>` : ''}
    <div class="section-title">How each figure was worked out</div>
    <div class="formulas">${d.worked.map((w) => html`<div class="formula ${w.ok ? '' : 'formula-bad'}">
      <div class="row"><span class="tag tag-ajax">${w.rule}</span><b>${w.label}</b>
        <span class="right">${w.ok ? html`<span class="t-ok small">${raw(icon('circle-check', 14))} holds</span>` : html`<span class="t-crit small">${raw(icon('circle-x', 14))} not met</span>`}</span></div>
      <div class="small muted" style="margin-top:4px">${w.formula}</div><code>${w.worked}</code>
      ${!w.ok && w.reported !== null ? html`<div class="small t-crit" style="margin-top:4px">The file says ${money2(w.reported)}; AjaxOS uses its own figure.</div>` : ''}</div>`)}</div>
    <div class="section-title">AP by category</div>
    <table class="dt"><thead><tr><th>Category</th><th class="num">AP paid</th><th style="width:22%">Share</th><th class="num">AP outstanding</th><th class="num">Open invoices</th></tr></thead><tbody>
      ${d.ap.rows.map((r) => html`<tr><td title="${r.long}">${r.label}${r.present ? '' : html` <span class="muted small">no sub-job</span>`}</td><td class="num">${r.present ? money2(r.ap_paid) : '—'}</td>
        <td><div class="sc-progress"><i style="width:${(r.share * 100).toFixed(1)}%;background:var(--series-1)"></i></div></td>
        <td class="num">${r.present ? money2(r.ap_out) : '—'}</td><td class="num">${r.present ? r.ap_open : '—'}</td></tr>`)}
    </tbody><tfoot><tr><td>Total</td><td class="num">${money2(d.ap.total)}</td><td></td><td class="num">${money2(d.ap.total_out)}</td><td></td></tr></tfoot></table>
    ${d.ap.main_warning ? html`<div class="callout warn">${raw(icon('triangle-alert', 17))}<div class="small">Half or more of this job's AP is posted to the main job number, which the export can't place in a category.</div></div>` : ''}
    <div class="section-title">Sub-jobs (${d.subs.length})</div>
    <div style="overflow:auto"><table class="dt"><thead><tr><th>Sub-job</th><th>Name</th><th>Category</th><th class="num">Cost</th><th class="num">Billed</th><th class="num">AP paid</th><th class="num">AP outstanding</th></tr></thead><tbody>
      ${d.subs.map((s) => html`<tr><td>${s.code}</td><td>${s.name}</td><td>${s.category}</td><td class="num">${money2(s.cost)}</td><td class="num">${money2(s.billed)}</td>
        <td class="num">${money2(s.ap_paid)}</td><td class="num">${money2(s.ap_out)}</td></tr>`)}</tbody></table></div>`);
}
