// ============================================================================
// Admin: Integrations (the connections to Procore, P6, Outbuild and CMiC) and
// Users & Permissions (who can open which tool).
//
// ELI5: Integrations is the fuse box - each card says whether that system is
// connected, which AjaxOS tools it feeds, and which settings it still needs.
// "Test" checks the credentials; "Sync now" pulls a project's records in.
// Users & Permissions shows every person's role and a grid of what each role can
// do in each tool (none / read / write / admin).
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw, timeAgo } from '../core/dom.js';
import { state, tool } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { openModal, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const MODE = { live: ['Connected', 'pill-ok'], demo: ['Demo data', 'pill-warn'], off: ['Not connected', 'pill-crit'] };
const LOGO = { procore: 'hammer', p6: 'chart-gantt', outbuild: 'calendar-range', cmic: 'landmark' };

export async function renderIntegrations(ctx) {
  const list = await api.get('/api/integrations');
  if (!ctx.isCurrent()) return;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'Integrations', crumbs: [['Ajax Building Company', '#/portfolio']], sub: 'Where AjaxOS gets its information. Credentials are read from the server settings, never stored in the browser.' })}
    <div class="int-grid">${list.map((c) => {
      const [label, cls] = MODE[c.mode];
      return html`<section class="panel int-card">
        <div class="row" style="align-items:flex-start"><span class="int-ic">${raw(icon(LOGO[c.key] || 'plug', 22))}</span>
          <div class="grow"><h3 style="font:600 20px var(--display)">${c.label}</h3><a class="small" href="${c.vendor_docs}" target="_blank" rel="noopener">API documentation</a></div>
          <span class="pill ${cls}">${label}</span></div>
        <div><div class="label" style="margin-bottom:6px">Feeds these tools</div><div class="row" style="flex-wrap:wrap;gap:6px">${c.feeds.map((f) => html`<span class="tag">${tool(f)?.name || f}</span>`)}</div></div>
        <div><div class="label" style="margin-bottom:6px">Server settings needed to go live</div><div class="row" style="flex-wrap:wrap;gap:6px">${c.env_vars.map((v) => html`<code class="env">${v}</code>`)}</div></div>
        <div class="small muted">${c.recent_runs.length ? html`Last sync ${timeAgo(c.recent_runs[0].started_at)}: ${c.recent_runs[0].message}` : 'Never synced.'}</div>
        <div class="row" style="margin-top:auto"><button class="btn" data-test="${c.key}">${raw(icon('activity', 15))}Test</button>
          <button class="btn" data-sync="${c.key}">${raw(icon('refresh-cw', 15))}Sync a project</button>
          <button class="btn btn-ghost right" data-uc="${c.label} connection setup" data-uc-note="Enter and rotate credentials from this page (stored in Azure Key Vault). For now set them as server environment variables - see .env.example.">${raw(icon('settings', 15))}Configure</button></div>
      </section>`;
    })}</div></div>`);
  const page = ctx.main.querySelector('.page');
  page.addEventListener('click', async (e) => {
    const t = e.target.closest('[data-test]');
    if (t) { const r = await api.post(`/api/integrations/${t.dataset.test}/test`); toast(r.message, r.ok ? 'ok' : 'warn', 5000); }
    const s = e.target.closest('[data-sync]');
    if (s) {
      const m = openModal({ title: 'Sync which project?', body: html`<div class="w-list">${state.projects.map((p) => html`<button class="w-row" style="width:100%;border:0;background:none;text-align:left;cursor:pointer" data-pid="${p.id}">
        ${raw(icon('building-2', 16))}<div class="w-main"><b>${p.number} ${p.name}</b></div>${raw(icon('chevron-right', 14))}</button>`)}</div>` });
      m.root.addEventListener('click', async (ev) => {
        const b = ev.target.closest('[data-pid]');
        if (!b) return;
        m.close();
        const run = await api.post(`/api/integrations/${s.dataset.sync}/sync/${b.dataset.pid}`);
        toast(run.message, run.ok ? 'ok' : 'warn', 5000);
        renderIntegrations(ctx);
      });
    }
  });
}

export async function renderUsers(ctx) {
  const [u, perms, audit] = await Promise.all([api.get('/api/users'), api.get('/api/meta/permissions'), api.get('/api/audit')]);
  if (!ctx.isCurrent()) return;
  const lvl = { none: '', read: 'R', write: 'W', admin: 'A' };
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'Users & Permissions', crumbs: [['Ajax Building Company', '#/portfolio']],
      actions: html`<button class="btn" data-uc="Microsoft Entra ID single sign-on" data-uc-note="Sign in with Ajax Microsoft 365 accounts and map Entra groups to AjaxOS roles.">${raw(icon('shield-check', 16))}Single sign-on</button>
        <button class="btn btn-primary" data-uc="Invite a user">${raw(icon('plus', 16))}Invite user</button>` })}
    <div data-slot="users"></div>
    <section class="panel" style="margin-top:14px"><div class="panel-head">${raw(icon('shield-check', 17))}<h3>What each role can do</h3>
      <span class="small muted right">R = read, W = write, A = admin. Set in ajaxos/registry.py.</span></div>
      <div style="overflow:auto"><table class="dt perm"><thead><tr><th>Tool</th>${perms.roles.map((r) => html`<th class="c" title="${r.blurb}">${r.label}</th>`)}</tr></thead><tbody>
        ${perms.tools.map((t) => html`<tr><td>${t.name}${t.status !== 'live' ? html` <span class="muted small">(under construction)</span>` : ''}</td>${perms.roles.map((r) => {
          const v = perms.grid[r.id][t.id];
          return html`<td class="c"><span class="lvl lvl-${v}">${lvl[v]}</span></td>`;
        })}</tr>`)}</tbody></table></div></section>
    <section class="panel" style="margin-top:14px"><div class="panel-head">${raw(icon('history', 17))}<h3>Audit trail</h3><span class="small muted right">Every change anyone makes in AjaxOS</span></div><div data-slot="audit"></div></section>
  </div>`);
  const page = ctx.main.querySelector('.page');
  new DataTable(page.querySelector('[data-slot=users]'), {
    id: 'users', rows: u.users, searchPlaceholder: 'Search people',
    columns: [
      { key: 'name', label: 'Name', render: (x) => html`<div class="row"><span class="avatar" style="width:26px;height:26px;font-size:11px;box-shadow:none">${x.initials}</span><b>${x.name}</b></div>` },
      { key: 'email', label: 'Email' },
      { key: 'title', label: 'Title' },
      { key: 'role', label: 'Role', filter: true, render: (x) => html`<select class="select input-sm" data-role="${x.id}" style="width:180px" ${x.id === state.user.id ? 'disabled' : ''}>${u.roles.map((r) => html`<option value="${r.id}" ${r.id === x.role ? 'selected' : ''}>${r.label}</option>`)}</select>` },
    ],
  });
  page.addEventListener('change', async (e) => {
    const s = e.target.closest('[data-role]');
    if (!s) return;
    try { const r = await api.patch(`/api/users/${s.dataset.role}`, { role: s.value }); toast(`${r.name} is now ${r.role_label}`, 'ok'); } catch (err) { toast(err.message, 'crit'); }
  });
  new DataTable(page.querySelector('[data-slot=audit]'), {
    id: 'audit', rows: audit, search: true, emptyText: 'No changes yet. Edit something and it shows up here.',
    columns: [
      { key: 'at', label: 'When', render: (x) => timeAgo(x.at) },
      { key: 'user', label: 'Who', filter: true },
      { key: 'project', label: 'Project', filter: true },
      { key: 'action', label: 'Action', filter: true },
      { key: 'target', label: 'What' },
      { key: 'detail', label: 'Detail', value: (x) => JSON.stringify(x.detail || ''), render: (x) => html`<span class="muted small">${x.detail ? JSON.stringify(x.detail).slice(0, 120) : ''}</span>` },
    ],
  });
}
