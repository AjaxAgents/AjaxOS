// ============================================================================
// My CMiC Jobs: the CMiC jobs you follow, and reports on the jobs you pick.
//
// ELI5: out of every job in CMiC, pick the handful you care about (say jobs 7,
// 34 and 102). They're saved for you, so this page always opens on just those:
// how underbilled each is, how that changed, cash, and any failed data checks.
// "New report" builds a report on any jobs you choose - add some, remove some -
// and the next report starts from the jobs and sections of your last one.
// Reports are yours only, rebuilt from the stored CMiC export each time you open
// one, and can be printed or downloaded as Excel. Company emails only.
// ============================================================================

import { api } from '../core/api.js';
import { dateLong, html, money, mount, pct, raw, timeAgo } from '../core/dom.js';
import { projectLink, setQuery } from '../core/router.js';
import { pageHead } from '../shell/page.js';
import { sparkline } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { confirmDialog, downloadFile, fromBase64, openModal, toast } from '../ui/overlay.js';
import { showCmicJob } from './cmic_job.js';

const SECTION_LABELS = { summary: 'Summary table', jobs: 'Every formula, per job', ap: 'AP by category', subjobs: 'Sub-jobs', trend: 'Underbilled by month' };

/** The My CMiC Jobs page: your followed jobs as cards with totals, a picker to add or remove them, and your saved reports. */
export async function render(ctx) {
  let d = await api.get('/api/cmic/mine');
  if (!ctx.isCurrent()) return;
  const label = (code) => { const j = d.all_jobs.find((x) => x.code === code); return j ? `${j.code} ${j.name}` : code; };

  const page = () => ctx.main.querySelector('.page');
  /** Draw the whole page from the latest data, then attach its listeners (the page element is new each time). */
  function draw() {
    const jobs = d.jobs;
    const sum = (k) => jobs.reduce((a, j) => a + (j[k] || 0), 0);
    const change = jobs.some((j) => j.under_change !== null) ? jobs.reduce((a, j) => a + (j.under_change || 0), 0) : null;
    mount(ctx.main, html`<div class="page">
      ${pageHead(ctx, {
        title: 'My CMiC Jobs', crumbs: [['Ajax Building Company', '#/portfolio']],
        sub: d.as_of ? `The CMiC jobs you follow, month-end ${dateLong(d.as_of)}. Saved just for you.` : 'No CMiC export is loaded yet.',
        actions: html`<a class="btn" href="#/c/cmic_data">${raw(icon('database', 16))}All CMiC data</a>
          <button class="btn btn-primary" data-act="new-report" ${d.as_of ? '' : 'disabled'}>${raw(icon('file-text', 16))}New report</button>`,
      })}
      <section class="panel cm-pick">
        <div class="panel-head">${raw(icon('star', 17))}<h3>Jobs you follow</h3><span class="small muted">${d.selection.length} picked</span>
          ${d.selection.length ? html`<button class="btn btn-ghost btn-sm right" data-act="clear">Clear all</button>` : ''}</div>
        <div class="panel-body">
          <div class="row" style="gap:8px;flex-wrap:wrap">
            <input class="input" list="cm-all-jobs" data-add placeholder="Add a job: type a number or name…" style="max-width:420px" aria-label="Add a CMiC job">
            <datalist id="cm-all-jobs">${d.all_jobs.filter((j) => !d.selection.includes(j.code)).map((j) => html`<option value="${j.code} — ${j.name}">${j.px}</option>`)}</datalist>
            <button class="btn" data-act="add">${raw(icon('plus', 15))}Add</button>
          </div>
          <div class="cm-chips">${d.selection.map((c) => html`<span class="cm-chip ${d.missing.includes(c) ? 'missing' : ''}" title="${d.missing.includes(c) ? 'Not in this month\'s CMiC export' : ''}">${label(c)}
            <button class="btn btn-ghost btn-icon btn-sm" data-remove="${c}" aria-label="Stop following ${c}">${raw(icon('x', 13))}</button></span>`)}
            ${d.selection.length ? '' : html`<span class="small muted">Nothing yet. Add jobs here, or star them on the CMiC Data page.</span>`}</div>
        </div>
      </section>
      ${jobs.length ? html`<section class="panel kpi-strip">
        <div class="kpi"><span class="kpi-label">Contract value</span><span class="kpi-value">${money(sum('contract'))}</span><span class="kpi-sub">${jobs.length} jobs</span></div>
        <div class="kpi"><span class="kpi-label">Underbilled</span><span class="kpi-value ${sum('under') > 0 ? 't-crit' : ''}">${money(jobs.reduce((a, j) => a + Math.max(0, j.under), 0))}</span>
          <span class="kpi-sub ${change > 0 ? 't-crit' : change < 0 ? 't-ok' : ''}">${change === null ? '' : `${change > 0 ? '+' : ''}${money(change)} since last month`}</span></div>
        <div class="kpi"><span class="kpi-label">Cash position</span><span class="kpi-value ${sum('cash') < 0 ? 't-crit' : ''}">${money(sum('cash'))}</span><span class="kpi-sub">AR paid − AP paid</span></div>
        <div class="kpi"><span class="kpi-label">AP outstanding</span><span class="kpi-value">${money(sum('ap_out'))}</span><span class="kpi-sub">${sum('ap_open')} open invoices</span></div>
        <div class="kpi"><span class="kpi-label">Data checks</span><span class="kpi-value ${jobs.some((j) => j.failed.length) ? 't-warn' : 't-ok'}">${jobs.filter((j) => !j.failed.length).length}/${jobs.length}</span><span class="kpi-sub">jobs with every check met</span></div>
      </section>
      <div class="cm-cards">${jobs.map((j) => html`<article class="panel cm-card" data-job="${j.code}" tabindex="0" role="button" aria-label="Open ${j.code} ${j.name}">
        <div class="row"><b>${j.code}</b><span class="muted small">${j.px}</span><span class="right">${j.failed.length ? html`<span class="pill pill-warn plain">${j.failed.join(' ')}</span>` : ''}</span></div>
        <div class="cm-name">${j.name}</div>
        <div class="row" style="align-items:flex-end;gap:10px"><div><div class="small muted">Underbilled</div><div class="kpi-value ${j.under > 0 ? '' : 't-ok'}" style="font-size:22px">${money(j.under)}</div>
          <div class="small ${j.under_change > 0 ? 't-crit' : j.under_change < 0 ? 't-ok' : 'muted'}">${j.under_change === null ? '—' : `${j.under_change > 0 ? '+' : ''}${money(j.under_change)}`}</div></div>
          <span class="right">${j.history.length > 1 ? raw(sparkline(j.history.map((h) => h.under), { width: 110, height: 34 })) : ''}</span></div>
        <div class="cm-figs small"><span>Billed <b>${j.pct_billed === null ? '—' : pct(j.pct_billed * 100, 0)}</b></span><span>Cash <b class="${j.cash < 0 ? 't-crit' : ''}">${money(j.cash)}</b></span>
          <span>${j.status}</span>${j.project_id ? html`<a href="${projectLink(j.project_id, 'billing')}" data-stop>In AjaxOS ${raw(icon('chevron-right', 12))}</a>` : ''}</div>
      </article>`)}</div>` : ''}
      <section class="panel" style="margin-top:14px">
        <div class="panel-head">${raw(icon('file-text', 17))}<h3>My reports</h3><span class="small muted right">Only you see these</span></div>
        ${d.reports.length ? html`<div class="w-list">${d.reports.map((r) => html`<div class="w-row cm-report-row">
          <div class="w-main"><b>${r.title}</b><small>${dateLong(r.as_of)} · ${r.job_codes.length} job${r.job_codes.length === 1 ? '' : 's'} · ${r.sections.map((s) => SECTION_LABELS[s]).join(', ')} · ${timeAgo(r.created_at)}</small></div>
          <div class="row" style="gap:4px"><button class="btn btn-sm" data-open-report="${r.id}">Open</button>
            <button class="btn btn-ghost btn-sm" data-excel="${r.id}" title="Download as Excel">${raw(icon('download', 14))}</button>
            <button class="btn btn-ghost btn-sm" data-again="${r.id}" title="New report starting from this one">${raw(icon('copy', 14))}</button>
            <button class="btn btn-ghost btn-sm" data-delete="${r.id}" aria-label="Delete ${r.title}">${raw(icon('trash-2', 14))}</button></div></div>`)}</div>`
          : html`<div class="empty small">No reports yet. "New report" picks any jobs, and the next report remembers them.</div>`}
      </section>
      <div data-slot="report"></div>
    </div>`);
    // The page element is new on every draw, so its listeners are attached again (never to #main).
    page().addEventListener('click', onClick);
    page().addEventListener('keydown', onKey);
  }
  draw();
  if (ctx.route.query.report) openReport(Number(ctx.route.query.report));

  /** Save which jobs you follow, re-fetch the page data and redraw, with a short confirmation. */
  async function saveSelection(codes, message) {
    try {
      await api.put('/api/cmic/mine', { codes });
      d = await api.get('/api/cmic/mine');
      if (!ctx.isCurrent()) return;
      draw();
      if (message) toast(message, 'ok', 1800);
    } catch (err) { toast(err.message, 'crit'); }
  }
  /**
   * Turn what was typed or picked in the job box ('25008 — Peachtree...' or a name) into a job code, or null if it matches
   * nothing.
   */
  function codeFrom(text) {
    const t = text.trim();
    const hit = d.all_jobs.find((j) => t === j.code || t.startsWith(`${j.code} —`) || t.toLowerCase() === j.name.toLowerCase());
    return hit?.code || null;
  }

  /**
   * Open a saved report below the page: summary table, month-by-month trend, and per-job formulas, AP and sub-jobs
   * (whichever sections it has), with Print and Excel.
   */
  async function openReport(id) {
    let r;
    try { r = await api.get(`/api/cmic/reports/${id}`); } catch (err) { toast(err.message, 'crit'); return; }
    if (!ctx.isCurrent()) return;
    setQuery({ report: id });
    const t = r.data.totals;
    const has = (s) => r.sections.includes(s);
    const host = page().querySelector('[data-slot=report]');
    mount(host, html`<section class="panel cm-report" id="cm-report" data-asof="${r.as_of}">
      <div class="panel-head">${raw(icon('file-text', 17))}<h3>${r.title}</h3><span class="small muted">Month-end ${dateLong(r.as_of)} · ${r.job_codes.length} jobs</span>
        <span class="right row" style="gap:6px"><button class="btn btn-sm" data-act="print-report">${raw(icon('printer', 14))}Print</button>
          <button class="btn btn-sm" data-excel="${r.id}">${raw(icon('download', 14))}Excel</button>
          <button class="btn btn-ghost btn-icon btn-sm" data-act="close-report" aria-label="Close report">${raw(icon('x', 15))}</button></span></div>
      <div class="panel-body">
        ${r.data.missing.length ? html`<div class="callout warn small">${raw(icon('triangle-alert', 16))}<div>Not in the ${dateLong(r.as_of)} CMiC export: ${r.data.missing.join(', ')}</div></div>` : ''}
        ${has('summary') ? html`<div style="overflow:auto"><table class="dt"><thead><tr><th>Job</th><th>Name</th><th>PX</th><th class="num">Contract</th><th class="num">Cost to date</th><th class="num">Billed to date</th>
          <th class="num">Underbilled</th><th class="num">Change</th><th class="num">Cash position</th><th class="num">AP outstanding</th><th>Checks</th></tr></thead><tbody>
          ${r.data.jobs.map((j) => html`<tr data-job="${j.code}"><td><b>${j.code}</b></td><td>${j.name}</td><td>${j.px}</td><td class="num">${money(j.contract)}</td><td class="num">${money(j.cost)}</td>
            <td class="num">${money(j.billed)}</td><td class="num strong">${money(j.under)}</td><td class="num">${j.under_change === null ? '—' : money(j.under_change)}</td>
            <td class="num ${j.cash < 0 ? 't-crit' : ''}">${money(j.cash)}</td><td class="num">${money(j.ap_out)}</td><td>${j.failed.join(' ') || '✓'}</td></tr>`)}</tbody>
          <tfoot><tr><td colspan="3">Total</td><td class="num">${money(t.contract)}</td><td class="num">${money(t.cost)}</td><td class="num">${money(t.billed)}</td><td class="num">${money(t.under)}</td><td></td>
            <td class="num">${money(t.cash)}</td><td class="num">${money(t.ap_out)}</td><td></td></tr></tfoot></table></div>` : ''}
        ${has('trend') ? html`<div class="section-title">Underbilled by month</div><div class="cm-trend">${Object.entries(r.data.history).map(([code, hs]) => html`<div class="row small" style="gap:10px">
          <b style="width:70px">${code}</b>${hs.length > 1 ? raw(sparkline(hs.map((h) => h.under), { width: 140, height: 26 })) : ''}${hs.map((h) => html`<span class="muted">${dateLong(h.as_of)} <b>${money(h.under)}</b></span>`)}</div>`)}</div>` : ''}
        ${Object.entries(r.data.detail).map(([code, det]) => html`<div class="section-title">${code} ${det.job.name}</div>
          ${has('jobs') ? html`<div class="formulas">${det.worked.map((w) => html`<div class="formula ${w.ok ? '' : 'formula-bad'}"><div class="row"><span class="tag tag-ajax">${w.rule}</span><b>${w.label}</b>
            <span class="right small ${w.ok ? 't-ok' : 't-crit'}">${w.ok ? 'holds' : 'not met'}</span></div><code>${w.worked}</code></div>`)}</div>` : ''}
          ${has('ap') ? html`<table class="dt"><thead><tr><th>AP category</th><th class="num">AP paid</th><th class="num">Share</th><th class="num">AP outstanding</th></tr></thead><tbody>
            ${det.ap.rows.map((a) => html`<tr><td>${a.label}</td><td class="num">${money(a.ap_paid)}</td><td class="num">${pct(a.share * 100, 0)}</td><td class="num">${money(a.ap_out)}</td></tr>`)}</tbody></table>` : ''}
          ${has('subjobs') ? html`<table class="dt"><thead><tr><th>Sub-job</th><th>Name</th><th>Category</th><th class="num">Cost</th><th class="num">Billed</th><th class="num">AP paid</th></tr></thead><tbody>
            ${det.subs.map((s) => html`<tr><td>${s.code}</td><td>${s.name}</td><td>${s.category}</td><td class="num">${money(s.cost)}</td><td class="num">${money(s.billed)}</td><td class="num">${money(s.ap_paid)}</td></tr>`)}</tbody></table>` : ''}`)}
        <div class="small muted" style="margin-top:10px">Built ${timeAgo(r.created_at)} from the stored CMiC export for ${dateLong(r.as_of)}. Every figure is CMiC's or a fixed formula (E1–E7, P1–P2).</div>
      </div></section>`);
    host.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /**
   * The New report dialog. It starts from your last report's jobs and sections (or from a report you chose to copy); add
   * or remove jobs, pick sections, then Build.
   */
  function builder(start) {
    const base = start || d.last_report;
    let picks = base ? [...base.job_codes] : [...d.selection];
    const sections = new Set(base ? base.sections : ['summary', 'jobs', 'ap', 'trend']);
    const m = openModal({
      title: start ? `New report from "${start.title}"` : 'New report', wide: true,
      body: html`<div class="col" style="gap:12px">
        <div class="row" style="gap:10px;flex-wrap:wrap">
          <label class="field grow"><span class="label">Title</span><input class="input" data-title maxlength="120" value="${base ? base.title : `CMiC report, ${dateLong(d.as_of)}`}"></label>
          <label class="field"><span class="label">Month-end</span><select class="select" data-asof>${d.months.slice().reverse().map((x) => html`<option value="${x}">${dateLong(x)}</option>`)}</select></label></div>
        <div><span class="label">Jobs in this report</span> <span class="small muted">${base ? `Starting from ${start ? 'that report' : 'your last report'}'s jobs.` : 'Starting from the jobs you follow.'}</span>
          <div class="row" style="gap:6px;margin:6px 0;flex-wrap:wrap"><input class="input" list="cm-all-jobs-r" data-radd placeholder="Add any job…" style="max-width:360px" aria-label="Add a job to the report">
            <datalist id="cm-all-jobs-r">${d.all_jobs.map((j) => html`<option value="${j.code} — ${j.name}">${j.px}</option>`)}</datalist>
            <button class="btn btn-sm" data-r="add">${raw(icon('plus', 14))}Add</button>
            <button class="btn btn-ghost btn-sm" data-r="mine">Use the jobs I follow</button>
            ${d.last_report ? html`<button class="btn btn-ghost btn-sm" data-r="last">Use my last report's jobs</button>` : ''}
            <button class="btn btn-ghost btn-sm" data-r="none">Remove all</button></div>
          <div class="cm-chips" data-picks></div></div>
        <div><span class="label">Sections</span><div class="row" style="gap:14px;flex-wrap:wrap;margin-top:6px">${Object.entries(SECTION_LABELS).map(([k, v]) => html`<label class="row small" style="gap:6px"><input type="checkbox" data-sec="${k}" ${sections.has(k) ? 'checked' : ''}>${v}</label>`)}</div></div>
      </div>`,
      actions: [{ label: 'Cancel' }, {
        label: 'Build report', kind: 'primary', onClick: async (close, root) => {
          if (!picks.length) { toast('Add at least one job.', 'warn'); return false; }
          const body = { title: root.querySelector('[data-title]').value.trim() || 'CMiC report', as_of: root.querySelector('[data-asof]').value,
            job_codes: picks, sections: [...root.querySelectorAll('[data-sec]:checked')].map((c) => c.dataset.sec) };
          try {
            const r = await api.post('/api/cmic/reports', body);
            d = await api.get('/api/cmic/mine');
            draw();
            await openReport(r.id);
          } catch (err) { toast(err.message, 'crit'); return false; }
          return true;
        },
      }],
    });
    const drawPicks = () => mount(m.root.querySelector('[data-picks]'), html`${picks.map((c) => html`<span class="cm-chip">${label(c)}<button class="btn btn-ghost btn-icon btn-sm" data-rremove="${c}" aria-label="Remove ${c} from the report">${raw(icon('x', 13))}</button></span>`)}
      ${picks.length ? '' : html`<span class="small muted">No jobs yet.</span>`}`);
    drawPicks();
    m.root.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-rremove]');
      if (rm) { picks = picks.filter((c) => c !== rm.dataset.rremove); drawPicks(); return; }
      const r = e.target.closest('[data-r]')?.dataset.r;
      if (r === 'add') {
        const inp = m.root.querySelector('[data-radd]');
        const code = codeFrom(inp.value);
        if (!code) { toast('Pick a job from the list.', 'warn'); return; }
        if (!picks.includes(code)) picks.push(code);
        inp.value = '';
      }
      if (r === 'mine') picks = [...d.selection];
      if (r === 'last' && d.last_report) picks = [...d.last_report.job_codes];
      if (r === 'none') picks = [];
      drawPicks();
    });
    m.root.querySelector('[data-radd]').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); m.root.querySelector('[data-r=add]').click(); } });
  }

  /** Keyboard: Enter in the job box adds it; Enter or Space on a job card opens it. */
  function onKey(e) {
    if (e.target.matches?.('[data-add]') && e.key === 'Enter') { e.preventDefault(); page().querySelector('[data-act=add]').click(); }
    if (e.target.matches?.('.cm-card') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); showCmicJob(e.target.dataset.job, d.as_of); }
  }
  /**
   * Every click on the page: remove a job, open a card, open/download/copy/delete a report, add a job, clear all, new
   * report, close or print the report.
   */
  async function onClick(e) {
    if (e.target.closest('[data-stop]')) return;
    const rm = e.target.closest('[data-remove]');
    if (rm) { await saveSelection(d.selection.filter((c) => c !== rm.dataset.remove), `${rm.dataset.remove} removed`); return; }
    const card = e.target.closest('.cm-card, tr[data-job]');
    if (card) { showCmicJob(card.dataset.job, card.closest('.cm-report')?.dataset.asof || d.as_of); return; }
    const open = e.target.closest('[data-open-report]');
    if (open) { await openReport(Number(open.dataset.openReport)); return; }
    const xl = e.target.closest('[data-excel]');
    if (xl) { const f = await api.get(`/api/cmic/reports/${xl.dataset.excel}/workbook`); downloadFile(f.filename, fromBase64(f.content_base64), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'); return; }
    const again = e.target.closest('[data-again]');
    if (again) { builder(d.reports.find((r) => String(r.id) === again.dataset.again)); return; }
    const del = e.target.closest('[data-delete]');
    if (del) {
      const r = d.reports.find((x) => String(x.id) === del.dataset.delete);
      if (!(await confirmDialog({ title: `Delete "${r.title}"?`, message: 'Only the saved report goes; CMiC data is untouched.', confirm: 'Delete', danger: true }))) return;
      await api.del(`/api/cmic/reports/${r.id}`);
      d = await api.get('/api/cmic/mine');
      setQuery({ report: null });
      draw();
      return;
    }
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'add') {
      const inp = page().querySelector('[data-add]');
      const code = codeFrom(inp.value);
      if (!code) { toast('Pick a job from the list (type its number or name).', 'warn'); return; }
      await saveSelection([...d.selection.filter((c) => c !== code), code], `${code} added`);
    } else if (act === 'clear') {
      if (await confirmDialog({ title: 'Stop following every job?', message: 'Your reports are kept.', confirm: 'Clear' })) await saveSelection([], 'Cleared');
    } else if (act === 'new-report') builder(null);
    else if (act === 'close-report') { mount(page().querySelector('[data-slot=report]'), ''); setQuery({ report: null }); }
    else if (act === 'print-report') { document.body.classList.add('printing-report'); window.print(); setTimeout(() => document.body.classList.remove('printing-report'), 500); }
  }
}
