// ============================================================================
// Admin: Integrations (the connections to Procore, P6, Outbuild and CMiC) and
// Users & Permissions (who can open which tool).
//
// ELI5: Integrations is the fuse box - each card says whether that system is
// connected, which AjaxOS tools it feeds, and which settings it still needs.
// "Test" checks the credentials; "Sync now" pulls a project's records in.
// Users & Permissions shows every person's role and a grid of what each role can
// do in each tool (none / read / write / admin). "Add person" creates an account with
// no password and shows a one-time setup code to hand over; the person chooses their
// own password with it on the sign-in page. "New code" does the same for someone who
// forgot theirs (their old password stops working).
//
// The CMiC data mart panel (Google BigQuery) shows the five read-only checks
// (BQ-1..BQ-5, see connectors/bigquery.py), the field map, and a table browser.
// AjaxOS reads nothing from BigQuery until every check is green.
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw, timeAgo } from '../core/dom.js';
import { state, tool } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { icon } from '../ui/icons.js';
import { formModal } from '../ui/form.js';
import { openDrawer, openModal, toast } from '../ui/overlay.js';
import { DataTable } from '../ui/table.js';

const MODE = { live: ['Connected', 'pill-ok'], demo: ['Demo data', 'pill-warn'], off: ['Not connected', 'pill-crit'] };
const LOGO = { procore: 'hammer', p6: 'chart-gantt', outbuild: 'calendar-range', cmic: 'landmark' };

/** The Integrations page: each outside system's status, its last sync runs, Test and Sync buttons, and the BigQuery panel. */
export async function renderIntegrations(ctx) {
  const [list, bq] = await Promise.all([api.get('/api/integrations'), api.get('/api/integrations/bigquery')]);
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
    })}</div>
    <div data-slot="bq" style="margin-top:14px">${bigQueryPanel(bq)}</div></div>`);
  const page = ctx.main.querySelector('.page');
  page.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-bq]');
    if (b && b.dataset.bq === 'check') {
      b.disabled = true;
      try {
        const r = await api.post('/api/integrations/bigquery/check');
        Object.assign(bq, { report: r.report, mapCheck: r.map_problems });
        toast(r.report.ok ? 'All read-only checks passed.' : 'Not safe to read yet: see the failed checks.', r.report.ok ? 'ok' : 'crit', 5000);
      } catch (err) { toast(err.message, 'crit', 7000); }
      mount(page.querySelector('[data-slot=bq]'), bigQueryPanel(bq));
    }
    if (b && b.dataset.bq === 'tables') browseTables(bq);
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

/** The BigQuery panel: its settings, the four read-only locks and whether each passed, and buttons to browse the CMiC tables. */
function bigQueryPanel(bq) {
  const done = bq.report ? Object.fromEntries(bq.report.checks.map((c) => [c.id, c])) : {};
  const setting = (label, value) => html`<div class="kv-row"><span class="muted">${label}</span><b>${value || html`<span class="t-crit">Not set</span>`}</b></div>`;
  const ready = bq.library && bq.configured;
  const allOk = bq.report && bq.report.ok;
  const mapProblems = bq.map.exists ? [...(bq.map.problems || []), ...(bq.mapCheck || [])] : [];
  return html`<section class="panel">
    <div class="panel-head">${raw(icon('database', 17))}<h3>CMiC data mart (Google BigQuery)</h3>
      <span class="pill ${allOk ? 'pill-ok' : 'pill-warn'}">${raw(icon('lock', 12))} Read-only</span>
      <span class="right row" style="gap:8px">
        <button class="btn" data-bq="tables" ${allOk ? '' : 'disabled'} title="${allOk ? '' : 'Run the read-only checks first'}">${raw(icon('table-2', 15))}Browse tables</button>
        <button class="btn btn-primary" data-bq="check" ${ready ? '' : 'disabled'}>${raw(icon('shield-check', 15))}Run read-only checks</button></span></div>
    ${!bq.library ? html`<div class="callout warn" style="margin:12px 16px 0">${raw(icon('info', 18))}<div><b>Runs on the AjaxOS server.</b>
        <div class="small">This copy can't reach Google (the browser preview never can). On the server: <code class="env">pip install google-cloud-bigquery</code></div></div></div>`
      : !bq.configured ? html`<div class="callout" style="margin:12px 16px 0">${raw(icon('info', 18))}<div><b>Not set up yet.</b>
        <div class="small">IT creates a read-only service account and sets the server settings below. Steps: docs/BIGQUERY.md.</div></div></div>` : ''}
    <div class="bq-grid">
      <div class="bq-col"><div class="label">Connection</div>
        ${setting('Project', bq.project)}${setting('Dataset', bq.dataset)}
        ${setting('Service account', bq.report ? bq.report.identity : bq.credentials ? (bq.credentials === 'json' ? 'Key from server secret' : 'Key file on server') : '')}
        ${setting('Query cap', `${bq.max_gb} GB per query`)}
        <div class="label" style="margin-top:12px">Field map</div>
        ${bq.map.exists ? html`${bq.map.kinds.map((k) => html`<div class="kv-row"><span class="muted">${k.label}</span><b>${k.table} · ${Object.keys(k.fields).length} fields</b></div>`)}`
          : html`<div class="small muted">No field map yet. Start from docs/bigquery_map.example.json.</div>`}
        ${mapProblems.map((p) => html`<div class="small t-crit" style="margin-top:4px">${p}</div>`)}
      </div>
      <div class="bq-col"><div class="label">Read-only checks ${bq.report ? html`<span class="muted small">· ${timeAgo(bq.report.checked_at)}</span>` : ''}</div>
        <div class="bq-checks">${bq.checks.map((c) => {
          const r = done[c.id];
          const level = !r ? 'todo' : r.ok ? 'pass' : 'fail';
          return html`<div class="check-row ${level}">${raw(icon(!r ? 'circle-dot' : r.ok ? 'circle-check' : 'circle-x', 16))}
            <div><b class="small">${c.id}</b> ${c.label}<div class="small muted">${r ? r.detail : 'Not run yet.'}</div></div></div>`;
        })}</div>
        <div class="small muted" style="padding:8px 0 0">AjaxOS reads nothing from BigQuery until every check is green.</div>
      </div>
    </div></section>`;
}

/** A drawer listing the CMiC dataset's tables (names and sizes only). */
async function browseTables(bq) {
  const dr = openDrawer({ title: `${bq.dataset} tables`, sub: html`<span class="tag">${bq.project}</span><span class="muted small">Names and sizes only</span>`, wide: true, body: html`<div data-slot="t"></div>` });
  let tables;
  try { tables = await api.get('/api/integrations/bigquery/tables'); } catch (err) { mount(dr.body, html`<div class="callout crit">${err.message}</div>`); return; }
  const mapped = new Set(bq.map.kinds.map((k) => k.table));
  new DataTable(dr.body.querySelector('[data-slot=t]'), {
    id: 'bq-tables', rows: tables.map((t) => ({ ...t, id: t.table })), searchPlaceholder: 'Search tables',
    onRowClick: (t) => openTable(t.table),
    columns: [
      { key: 'table', label: 'Table', render: (t) => html`<b>${t.table}</b>${mapped.has(t.table) ? html` <span class="pill pill-ok plain">mapped</span>` : ''}` },
      { key: 'rows', label: 'Rows', num: true, render: (t) => (t.rows ?? '').toLocaleString() },
      { key: 'columns', label: 'Columns', num: true },
      { key: 'modified', label: 'Updated', render: (t) => (t.modified ? timeAgo(t.modified) : '') },
      { key: 'type', label: 'Type', filter: true, hidden: true },
    ],
  });
}

/** A drawer with one table's columns and which AjaxOS field each feeds, plus a 20-row preview button (audited). */
async function openTable(name) {
  const dr = openDrawer({ title: name, sub: html`<span class="muted small">Columns, and which AjaxOS field each one feeds</span>`, wide: true,
    body: html`<div data-slot="cols"></div><div class="row" style="margin-top:12px"><button class="btn" data-preview>${raw(icon('eye', 15))}Preview 20 rows</button>
      <span class="small muted">Recorded in the audit trail. Reading pages of a table costs nothing in BigQuery.</span></div><div data-slot="rows" style="margin-top:12px"></div>` });
  let t;
  try { t = await api.get(`/api/integrations/bigquery/tables/${encodeURIComponent(name)}`); } catch (err) { mount(dr.body, html`<div class="callout crit">${err.message}</div>`); return; }
  new DataTable(dr.body.querySelector('[data-slot=cols]'), {
    id: 'bq-cols', rows: t.columns.map((c) => ({ ...c, id: c.name })), searchPlaceholder: 'Search columns',
    columns: [
      { key: 'name', label: 'Column', render: (c) => html`<code class="env">${c.name}</code>` },
      { key: 'type', label: 'Type', filter: true },
      { key: 'mapped_to', label: 'Feeds AjaxOS', render: (c) => (c.mapped_to ? html`<span class="pill pill-ok plain">${c.mapped_to}</span>` : '') },
      { key: 'description', label: 'Description' },
    ],
  });
  dr.body.querySelector('[data-preview]').addEventListener('click', async (e) => {
    e.currentTarget.disabled = true;
    try {
      const p = await api.get(`/api/integrations/bigquery/tables/${encodeURIComponent(name)}/preview`);
      mount(dr.body.querySelector('[data-slot=rows]'), html`<div style="overflow:auto;max-height:420px"><table class="dt"><thead><tr>${p.columns.map((c) => html`<th>${c}</th>`)}</tr></thead>
        <tbody>${p.rows.map((r) => html`<tr>${r.map((v) => html`<td class="small">${v === null ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v)}</td>`)}</tr>`)}</tbody></table></div>`);
    } catch (err) { toast(err.message, 'crit', 7000); }
  });
}

/**
 * The Users & Permissions page: everyone's role and CMiC access (admins can change both), the role-by-tool grid, and the
 * audit trail.
 */
export async function renderUsers(ctx) {
  const [u, perms, audit] = await Promise.all([api.get('/api/users'), api.get('/api/meta/permissions'), api.get('/api/audit')]);
  if (!ctx.isCurrent()) return;
  const lvl = { none: '', read: 'R', write: 'W', admin: 'A' };
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'Users & Permissions', crumbs: [['Ajax Building Company', '#/portfolio']],
      actions: html`<button class="btn" data-uc="Microsoft Entra ID single sign-on" data-uc-note="Sign in with Ajax Microsoft 365 accounts and map Entra groups to AjaxOS roles.">${raw(icon('shield-check', 16))}Single sign-on</button>
        <button class="btn btn-primary" data-act="add-person">${raw(icon('plus', 16))}Add person</button>` })}
    <div data-slot="users"></div>
    <section class="panel" style="margin-top:14px"><div class="panel-head">${raw(icon('shield-check', 17))}<h3>What each role can do</h3>
      <span class="small muted right">R = read, W = write, A = admin. Set in ajaxos/registry.py.</span></div>
      <div style="overflow:auto"><table class="dt perm"><thead><tr><th>Tool</th>${perms.roles.map((r) => html`<th class="c" title="${r.blurb}">${r.label}</th>`)}</tr></thead><tbody>
        ${perms.tools.map((t) => html`<tr><td>${t.name}${t.status !== 'live' ? html` <span class="muted small">(under construction)</span>` : ''}${t.gate === 'cmic' ? html` <span class="pill plain" title="Also needs a company email (${u.cmic_domains.join(', ')}) or an admin's Always">company email</span>` : ''}</td>${perms.roles.map((r) => {
          const v = perms.grid[r.id][t.id];
          return html`<td class="c"><span class="lvl lvl-${v}">${lvl[v]}</span></td>`;
        })}</tr>`)}</tbody></table></div></section>
    <section class="panel" style="margin-top:14px"><div class="panel-head">${raw(icon('history', 17))}<h3>Audit trail</h3><span class="small muted right">Every change anyone makes in AjaxOS</span></div><div data-slot="audit"></div></section>
  </div>`);
  const page = ctx.main.querySelector('.page');
  const people = new DataTable(page.querySelector('[data-slot=users]'), {
    id: 'users', rows: u.users, searchPlaceholder: 'Search people',
    columns: [
      { key: 'name', label: 'Name', render: (x) => html`<div class="row"><span class="avatar" style="width:26px;height:26px;font-size:11px;box-shadow:none">${x.initials}</span><b>${x.name}</b></div>` },
      { key: 'email', label: 'Email' },
      { key: 'title', label: 'Title' },
      { key: 'role', label: 'Role', filter: true, render: (x) => html`<select class="select input-sm" data-role="${x.id}" style="width:180px" ${x.id === state.user.id ? 'disabled' : ''}>${u.roles.map((r) => html`<option value="${r.id}" ${r.id === x.role ? 'selected' : ''}>${r.label}</option>`)}</select>` },
      { key: 'cmic_ok', label: 'CMiC data', filter: true, value: (x) => (x.cmic_ok ? 'Can see' : 'Blocked'),
        render: (x) => html`<div class="row" style="gap:8px"><select class="select input-sm" data-cmic="${x.id}" style="width:150px" aria-label="CMiC data access for ${x.name}">
          ${[['auto', 'By email domain'], ['always', 'Always'], ['never', 'Never']].map(([v, l]) => html`<option value="${v}" ${v === x.cmic_access ? 'selected' : ''}>${l}</option>`)}</select>
          ${x.cmic_ok ? html`<span class="pill pill-ok plain">Can see</span>` : html`<span class="pill plain">Blocked</span>`}</div>` },
      { key: 'password_set', label: 'Sign-in', filter: true, value: (x) => (x.password_set ? 'Active' : x.setup_pending ? 'Code given' : 'No password'),
        render: (x) => html`<div class="row" style="gap:8px">${x.password_set ? html`<span class="pill pill-ok plain">Active</span>`
          : x.setup_pending ? html`<span class="pill pill-warn plain" title="Code works until ${new Date(x.setup_expires_at).toLocaleDateString()}">Code given</span>`
            : html`<span class="pill plain">No password</span>`}
          ${x.id === state.user.id ? '' : html`<button class="btn btn-ghost btn-sm" data-code="${x.id}" title="Give ${x.name} a new one-time setup code (their current password stops working)">${raw(icon('rotate-ccw', 14))}New code</button>`}</div>` },
    ],
  });
  // Show a setup code once, with a copy button and what to tell the person. AjaxOS keeps no copy of the code.
  const showCode = (person, code) => openModal({
    title: `Setup code for ${person.name}`,
    body: html`<p>Give this code to ${person.name} (${person.email}). On the AjaxOS sign-in page they choose <b>First time here? Use a setup code</b>, then enter their email, this code and a new password.</p>
      <div class="row" style="gap:10px;margin:14px 0"><code style="font-size:22px;letter-spacing:.12em;padding:8px 12px;border-radius:8px;background:var(--surface-2)">${code}</code>
        <button class="btn" data-copy>${raw(icon('copy', 15))}Copy</button></div>
      <p class="small muted">It works once and expires ${new Date(person.setup_expires_at).toLocaleDateString()}. AjaxOS doesn't keep a copy, so this is the only time you'll see it.</p>`,
    actions: [{ label: 'Done', kind: 'primary' }],
  }).root.querySelector('[data-copy]').addEventListener('click', async (e) => {
    try { await navigator.clipboard.writeText(code); toast('Copied', 'ok'); } catch { e.target.closest('.modal').querySelector('code').focus(); }
  });
  // Put a changed or new person into the table without reloading the page.
  const upsert = (person) => {
    const i = u.users.findIndex((x) => x.id === person.id);
    if (i >= 0) u.users[i] = person; else u.users.push(person);
    people.setRows(u.users);
  };
  page.addEventListener('click', async (e) => {
    if (e.target.closest('[data-act=add-person]')) {
      formModal({
        title: 'Add a person', submitLabel: 'Add and show setup code',
        intro: html`<p class="muted small">They get no password. You'll see a one-time setup code to give them; they use it to choose their own.</p>`,
        fields: [
          { name: 'name', label: 'Name', required: true },
          { name: 'email', label: 'Email', type: 'email', required: true, placeholder: 'name@ajaxbuilding.com' },
          { name: 'title', label: 'Job title' },
          { name: 'role', label: 'Role', type: 'select', value: 'viewer', options: u.roles.map((r) => [r.id, r.label]) },
        ],
        onSubmit: async (v) => { const r = await api.post('/api/users', v); upsert(r.user); showCode(r.user, r.setup_code); },
      });
      return;
    }
    const b = e.target.closest('[data-code]');
    if (!b) return;
    const person = u.users.find((x) => x.id === Number(b.dataset.code));
    openModal({
      title: `New setup code for ${person.name}?`,
      body: html`<p>${person.password_set ? html`Their current password stops working and they're signed out everywhere. ` : ''}You'll see a one-time code to give them, valid for 7 days.</p>`,
      actions: [{ label: 'Cancel', kind: 'ghost' }, {
        label: 'Make new code', kind: 'primary', onClick: async () => {
          try { const r = await api.post(`/api/users/${person.id}/setup-code`); upsert(r.user); showCode(r.user, r.setup_code); } catch (err) { toast(err.message, 'crit'); }
        },
      }],
    });
  });
  page.addEventListener('change', async (e) => {
    const s = e.target.closest('[data-role]');
    const c = e.target.closest('[data-cmic]');
    if (s) {
      try { const r = await api.patch(`/api/users/${s.dataset.role}`, { role: s.value }); toast(`${r.name} is now ${r.role_label}`, 'ok'); } catch (err) { toast(err.message, 'crit'); }
    }
    if (c) {
      try {
        const r = await api.patch(`/api/users/${c.dataset.cmic}`, { cmic_access: c.value });
        toast(`${r.name} ${r.cmic_ok ? 'can now see' : 'can no longer see'} CMiC data.`, r.cmic_ok ? 'ok' : 'warn');
        Object.assign(u.users.find((x) => x.id === r.id), r);
        mount(c.closest('td'), html`<div class="row" style="gap:8px">${c}${r.cmic_ok ? html`<span class="pill pill-ok plain">Can see</span>` : html`<span class="pill plain">Blocked</span>`}</div>`);
      } catch (err) { toast(err.message, 'crit'); }
    }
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
