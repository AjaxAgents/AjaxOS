// ============================================================================
// Directory: who's who. The project directory lists the team and every company
// working on the job; the company directory lists every firm Ajax works with.
//
// ELI5: a phone book, with search, that's always in step with Procore.
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw } from '../core/dom.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { openDrawer } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const KIND = { ajax: 'Ajax', subcontractor: 'Subcontractor', architect: 'Architect', engineer: 'Engineer', supplier: 'Supplier', owner: 'Owner' };

/** A company's drawer: kind, trade, phone, email and its people. */
function companyDrawer(c) {
  openDrawer({
    title: c.name, sub: html`<span class="pill plain">${KIND[c.kind] || c.kind}</span><span>${c.trade}</span>`,
    body: html`<dl class="facts"><dt>City</dt><dd>${c.city || '—'}</dd><dt>Phone</dt><dd>${c.phone || '—'}</dd><dt>Email</dt><dd>${c.email ? html`<a href="mailto:${c.email}">${c.email}</a>` : '—'}</dd></dl>
      <div><div class="section-title">People</div><div class="w-list" style="border:1px solid var(--line-soft);border-radius:var(--r)">${c.contacts.map((p) => html`<div class="w-row">
        <span class="avatar" style="width:30px;height:30px;box-shadow:none;background:var(--ajax-100);color:var(--ajax)">${p.name.split(' ').map((x) => x[0]).join('')}</span>
        <div class="w-main"><b>${p.name}</b><small>${p.title}</small></div><div class="w-side small"><a href="mailto:${p.email}">${p.email}</a><div class="muted">${p.phone}</div></div></div>`)}</div></div>`,
  });
}

const columns = [
  { key: 'name', label: 'Company', render: (c) => html`<span class="link-cell">${c.name}</span>` },
  { key: 'kind', label: 'Type', filter: true, group: true, value: (c) => KIND[c.kind] || c.kind },
  { key: 'trade', label: 'Trade', filter: true, group: true },
  { key: 'city', label: 'City', filter: true },
  { key: 'phone', label: 'Phone' },
  { key: 'email', label: 'Email', render: (c) => html`<a href="mailto:${c.email}">${c.email}</a>` },
  { key: 'contacts', label: 'People', num: true, value: (c) => c.contacts.length },
];

/** A project's Directory: the team and the companies working on it. */
export async function renderProject(ctx) {
  const d = await api.get(`/api/projects/${ctx.project.id}/directory`);
  if (!ctx.isCurrent()) return;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { actions: html`<button class="btn" data-uc="Invite someone to the project" data-uc-source="procore">${raw(icon('plus', 16))}Invite</button>` })}
    <div class="grid grid-4" style="margin-bottom:14px">${d.team.map((t) => html`<div class="panel" style="padding:14px;display:flex;gap:12px;align-items:center">
      <span class="avatar" style="box-shadow:none">${t.name.split(' ').map((x) => x[0]).join('')}</span><div><b>${t.name}</b><div class="small muted">${t.role}</div></div></div>`)}</div>
    <div data-slot="t"></div></div>`);
  new DataTable(ctx.main.querySelector('[data-slot=t]'), { id: 'directory', rows: d.companies, columns, searchPlaceholder: 'Search companies and trades', onRowClick: companyDrawer, footNote: `Owner: ${d.client}` });
}

/** The Company Directory: every subcontractor, supplier and design firm. */
export async function renderCompany(ctx) {
  const rows = await api.get('/api/companies');
  if (!ctx.isCurrent()) return;
  mount(ctx.main, html`<div class="page">${pageHead(ctx, { title: 'Company Directory', crumbs: [['Ajax Building Company', '#/portfolio']],
    actions: html`<button class="btn" data-uc="Add a company" data-uc-source="procore">${raw(icon('plus', 16))}Add company</button>` })}<div data-slot="t"></div></div>`);
  const t = new DataTable(ctx.main.querySelector('[data-slot=t]'), { id: 'company_directory', rows, columns, searchPlaceholder: 'Search companies and trades', onRowClick: companyDrawer, group: 'kind' });
  if (ctx.route.query.open) { const c = rows.find((x) => x.id === Number(ctx.route.query.open)); if (c) { t.select(c.id); companyDrawer(c); } }
}
