// ============================================================================
// One CMiC job, explained: the drawer that opens when you click a job on the
// Underbilling, CMiC Data or My CMiC Jobs pages.
//
// ELI5: shows the job's month-end figures the way CMiC reported them, then
// works every formula out with the real numbers (E1 underbilled = cost − billed,
// and so on) and says when CMiC's own figure disagrees. Below that: what the
// job has paid out, split by category (GCs, GRs, Trades, Insurance...), and
// every sub-job. The server side is services/cmic_snapshots.py:job_detail.
// ============================================================================

import { api } from '../core/api.js';
import { dateLong, html, money, money2, raw } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { sparkline } from '../ui/charts.js';
import { icon } from '../ui/icons.js';
import { openDrawer } from '../ui/overlay.js';

/** Open the drawer for job `code` at month-end `asOf`, reading from `endpoint` (each page has its own guarded route). */
export async function showCmicJob(code, asOf, endpoint = '/api/cmic/jobs') {
  const dr = openDrawer({ title: `Job ${code}`, wide: true, body: html`<div class="empty small">Loading…</div>` });
  let d;
  try { d = await api.get(`${endpoint}/${encodeURIComponent(code)}?as_of=${asOf}`); } catch (err) { dr.setBody(html`<div class="callout crit">${err.message}</div>`); return; }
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
