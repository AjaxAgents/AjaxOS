// ============================================================================
// Underbilling (company): the month-end Adjusted Underbillings schedule.
//
// ELI5: this is the BGI Underbilling Report rebuilt inside AjaxOS. For a chosen
// month-end it lists every job where we've spent more than we've billed, splits
// them into "not started" and "in process", rolls jobs under $10,000 into one
// line, and shows what moved since last month. Click any line to see the formula
// with the real numbers in it. The "Data check" box re-runs every rule.
// ============================================================================

import { api } from '../core/api.js';
import { dateLong, html, money, mount, raw } from '../core/dom.js';
import { projectLink } from '../core/router.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { printPage } from '../ui/overlay.js';
import { showFormulas } from './financials.js';

export async function render(ctx) {
  let data = await api.get('/api/company/underbilling');
  if (!ctx.isCurrent()) return;

  const draw = () => {
    const s = data.schedule;
    const section = (sec) => html`<tbody>
      <tr class="ub-sec"><td colspan="7">${sec.label} <span class="muted">(${sec.lines.length})</span></td></tr>
      ${sec.lines.length ? sec.lines.map((ln) => html`<tr data-job="${ln.job_code}">
        <td class="num muted">${ln.rank}</td>
        <td><a href="${projectLink(s.project_ids[ln.job_code], 'billing')}" data-nodrawer>${ln.job_code}</a></td>
        <td>${ln.job_name}${ln.is_new ? html` <span class="pill pill-info plain">New</span>` : ''}</td>
        <td>${ln.project_executive}</td>
        <td class="num">${ln.prior === null ? '—' : money(Math.max(ln.prior, 0))}</td>
        <td class="num strong">${money(ln.underbilled)}</td>
        <td class="num ${ln.change > 0 ? 't-crit' : ln.change < 0 ? 't-ok' : ''}">${ln.change === null ? '—' : `${ln.change > 0 ? '+' : ''}${money(ln.change)}`}</td></tr>`)
        : html`<tr><td colspan="7" class="muted" style="padding:10px 12px">None</td></tr>`}
      <tr class="ub-sub"><td colspan="5">Subtotal, ${sec.label.toLowerCase()}</td><td class="num">${money(sec.subtotal)}</td><td></td></tr></tbody>`;
    mount(ctx.main, html`<div class="page">
      ${pageHead(ctx, { title: 'Underbilling', crumbs: [['Ajax Building Company', '#/portfolio']], sub: 'Month-end Adjusted Underbillings schedule, built with the BGI rules.',
        actions: html`<select class="select" data-act="period" style="width:auto">${data.periods.slice().reverse().map((p) => html`<option value="${p}" ${p === data.period ? 'selected' : ''}>${dateLong(p)}</option>`)}</select>
          <button class="btn" data-act="print">${raw(icon('printer', 16))}Print</button>
          <button class="btn" data-uc="Underbilling export (PDF and CSV)">${raw(icon('download', 16))}Export</button>` })}
      <div class="split" style="grid-template-columns:minmax(0,1fr) 320px">
        <section class="panel">
          <div class="panel-head"><h3>Adjusted underbillings, ${dateLong(data.period)}</h3><span class="right kpi-value" style="font-size:24px">${money(s.total)}</span></div>
          <table class="dt ub"><thead><tr><th class="num">Rank</th><th>Job</th><th>Name</th><th>Project executive</th><th class="num">Last month</th><th class="num">This month</th><th class="num">Change</th></tr></thead>
            ${section(s.sections.IN_PROCESS)}${section(s.sections.NOT_STARTED)}
            <tbody><tr class="ub-sec"><td colspan="5">${s.small.label} <span class="muted">(${s.small.count} jobs)</span></td><td class="num strong">${money(s.small.amount)}</td><td></td></tr></tbody>
            <tfoot><tr><td colspan="5">Total</td><td class="num">${money(s.total)}</td><td></td></tr></tfoot></table>
        </section>
        <aside class="col" style="gap:14px">
          <section class="panel"><div class="panel-head">${raw(icon('shield-check', 17))}<h3>Data check</h3></div>
            <div class="w-list">${s.checks.map((c) => html`<div class="check-row ${c.ok ? 'pass' : 'fail'}">${raw(icon(c.ok ? 'circle-check' : 'circle-x', 16))}
              <div class="grow"><div class="strong">${c.rule}</div><div class="small muted">${c.detail}</div></div></div>`)}</div></section>
          <div class="callout"><span>${raw(icon('info', 17))}</span><div class="small">Every figure is a fixed formula on CMiC data: E1 underbilled = cost to date − billed to date. Click a job to see its numbers worked out. Rules match BGI's docs/RULES.md.</div></div>
          <div class="callout warn"><span>${raw(icon('triangle-alert', 17))}</span><div class="small">BGI still needs changes to request the right fields from CMiC. Until the CMiC connector is live this page runs on demo figures.</div></div>
        </aside></div></div>`);
    const page = ctx.main.querySelector('.page');
    page.querySelector('[data-act=period]').addEventListener('change', async (e) => { data = await api.get(`/api/company/underbilling?period=${e.target.value}`); draw(); });
    page.querySelector('[data-act=print]').addEventListener('click', () => printPage());
    page.querySelectorAll('tr[data-job]').forEach((tr) => tr.addEventListener('click', (e) => {
      if (e.target.closest('[data-nodrawer]')) return;
      const job = s.jobs.find((j) => j.job_code === tr.dataset.job);
      showFormulas(`${job.job_code} ${job.job_name}`, job.figures, job.flags);
    }));
  };
  draw();
}
