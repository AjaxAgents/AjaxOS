// ============================================================================
// The shell: the frame that stays put while pages change.
//
//  ┌ top bar ────────────────────────────────────────────────────────────────┐
//  │ Ajax logo │ Company ▾ │ Project ▾ │ Tool ▾ │      search  ?  bell  avatar │
//  ├──────┬──────────────────────────────────────────────────────────────────┤
//  │ rail │  the current page (drawn by a module in /views)                  │
//  └──────┴──────────────────────────────────────────────────────────────────┘
//
// ELI5: the top bar is how you jump anywhere (project, tool, search). The rail on
// the left is YOUR shortcut list - star tools in the Tools menu to pin them, drag
// them into any order, collapse the rail for more room. All of it is remembered.
// ============================================================================

import { api } from '../core/api.js';
import { $, debounce, el, esc, html, raw, timeAgo } from '../core/dom.js';
import { companyLink, go, parseRoute, projectLink } from '../core/router.js';
import { can, getPref, listen, project, refreshProjects, setPref, state, tool, applyLookPrefs } from '../core/store.js';
import { sortable } from '../ui/dnd.js';
import { icon } from '../ui/icons.js';
import { formModal } from '../ui/form.js';
import { closePopover, menu, openModal, popover, toast, underConstruction } from '../ui/overlay.js';

const DEFAULT_PINS = {
  admin: ['home', 'schedule', 'submittals', 'rfis', 'daily_log', 'deliveries', 'inspections', 'budget', 'status_report'],
  executive: ['home', 'status_report', 'budget', 'billing', 'change_orders', 'schedule'],
  project_manager: ['home', 'submittals', 'rfis', 'schedule', 'change_orders', 'budget', 'status_report', 'directory'],
  superintendent: ['home', 'daily_log', 'deliveries', 'inspections', 'lookahead', 'schedule', 'rfis'],
  scheduler: ['home', 'schedule', 'lookahead', 'submittals', 'status_report'],
  viewer: ['home', 'schedule', 'submittals', 'rfis', 'directory'],
};
const COMPANY_TOOLS = ['portfolio', 'underbilling', 'cmic_data', 'cmic_mine', 'company_directory', 'ahj_directory', 'integrations', 'users', 'cheatsheet'];
const SOURCE_LABEL = { procore: 'Procore', p6: 'Primavera P6', outbuild: 'Outbuild', cmic: 'CMiC', ajaxos: 'AjaxOS' };

/** The tools pinned to your side rail (your own choice, or the default for your role). */
export const pins = () => (getPref('rail:pins', DEFAULT_PINS[state.user.role] || DEFAULT_PINS.viewer)).filter((id) => tool(id));
/** A data source's display name ('p6' -> 'Primavera P6'). */
export const sourceLabel = (s) => SOURCE_LABEL[s] || s;

/** The project to use when someone opens a project tool from a company page. */
export function currentPid() {
  const r = parseRoute();
  if (r.name === 'project') return r.pid;
  const last = getPref('last:project');
  return project(last) ? last : state.projects[0]?.id;
}

/** Where a tool lives: a project address or a company address. */
export function toolHref(t, pid = currentPid()) {
  return t.scope === 'company' ? companyLink(t.id) : projectLink(pid, t.id);
}

/** The hazard-tape sentence for a tool that isn't on: what it's waiting for (live site), or that it isn't built yet. */
export function waitingNote(t) {
  return t.waiting_for?.length ? `It starts working when ${t.waiting_for.join(' or ')} is connected.` : 'Not yet implemented.';
}

/** Open a tool - or show the hazard tape if it's not on yet, explain a lock, or say there are no projects yet. */
export function openTool(t, pid) {
  if (!t) return;
  if (t.permission === 'none') {
    openModal({ title: 'No access', body: html`<p>Your role (${state.user.role_label}) can't open <b>${t.name}</b>. Ask an AjaxOS administrator if you need it.</p>`, actions: [{ label: 'OK', kind: 'primary' }] });
    return;
  }
  if (t.status !== 'live') {
    underConstruction(t.name, { note: t.blurb ? `${t.blurb} ${waitingNote(t)}` : waitingNote(t), source: t.waiting_for?.length ? '' : t.source });
    return;
  }
  if (t.scope === 'project' && !state.projects.length) {
    openModal({ title: 'No projects yet', body: noProjectsText(), actions: [{ label: 'OK', kind: 'primary' }] });
    return;
  }
  go(toolHref(t, pid));
}

/** What to say when someone opens a project tool but has no projects (a new live site, or not on any team yet). */
export function noProjectsText() {
  const portfolio = tool('portfolio');
  const admin = state.user.role === 'admin';
  return portfolio?.waiting_for?.length
    ? html`<p>Projects arrive when ${portfolio.waiting_for.join(' or ')} is connected.${admin ? " Until then you can add one by hand to use the tools that run on AjaxOS's own lists, like Submittal & RFI Health." : ' Until then an administrator can add projects by hand.'}</p>
      ${admin ? html`<button class="btn btn-primary" data-add-project style="margin-top:10px">${raw(icon('plus', 16))}Add a project</button>` : ''}`
    : html`<p>You aren't on any project team yet. Ask an AjaxOS administrator to add you to one.</p>`;
}

/** Admins: add a project by hand (job number, name, client, place, stage), then open its home page. */
export function addProjectDialog() {
  formModal({
    title: 'Add a project', submitLabel: 'Add project',
    intro: html`<p class="small muted">Use the real Ajax job number: it's how the project is matched to the same job in Procore, P6 and CMiC once they're connected.</p>`,
    fields: [
      { name: 'number', label: 'Job number', required: true, placeholder: '24-031' },
      { name: 'name', label: 'Project name', required: true },
      { name: 'client', label: 'Client', span: 2 },
      { name: 'city', label: 'City' },
      { name: 'state', label: 'State', placeholder: 'FL' },
      { name: 'stage', label: 'Stage', type: 'select', value: 'Construction', options: ['Preconstruction', 'Construction', 'Closeout', 'Warranty'].map((x) => [x, x]) },
    ],
    onSubmit: async (v) => {
      const p = await api.post('/api/projects', v);
      await refreshProjects();
      toast(`${p.number} added`, 'ok');
      go(projectLink(p.id, 'home'));
    },
  });
}

// ============================================================================ build
export function buildShell(root) {
  root.innerHTML = '';
  const app = el(html`<div class="app ${getPref('rail:collapsed', false) ? 'rail-collapsed' : ''}">
    <header class="topbar">
      <a class="brand" href="#/portfolio" aria-label="AjaxOS home"><img src="static/img/ajax-logo-white.png" alt="Ajax"><span class="os">OS</span></a>
      <button class="tb-btn tb-fixed" data-tb="company" aria-haspopup="menu"><span class="tb-label"><small>Company</small><span>Ajax Building Co.</span></span>${raw(icon('chevron-down', 15))}</button>
      <div class="tb-sep"></div>
      <button class="tb-btn" data-tb="project" aria-haspopup="menu"><span class="tb-label"><small>Project</small><span data-slot="project">Select a project</span></span>${raw(icon('chevron-down', 15))}</button>
      <div class="tb-sep"></div>
      <button class="tb-btn tb-fixed" data-tb="tools" aria-haspopup="menu"><span class="tb-label"><small>Tool</small><span data-slot="tool">Portfolio</span></span>${raw(icon('chevron-down', 15))}</button>
      <button class="tb-search" data-tb="search" aria-label="Search everything">${raw(icon('search', 16))}<span>Search projects, items, tools</span><kbd>Ctrl K</kbd></button>
      ${window.AjaxOSPreview ? html`<button class="demo-flag" data-tb="demo">Browser preview</button>` : state.app.demo_mode ? html`<button class="demo-flag" data-tb="demo">Demo data</button>` : ''}
      <button class="tb-btn tb-icon" data-tb="help" aria-label="Help" data-tip="Help" data-tip-pos="below">${raw(icon('circle-help', 19))}</button>
      <button class="tb-btn tb-icon" data-tb="notes" aria-label="Notifications">${raw(icon('bell', 19))}<span class="badge hidden" data-slot="badge"></span></button>
      <button class="tb-btn" data-tb="me" aria-label="Your account" style="padding:0 4px 0 6px"><span class="avatar">${state.user.initials}</span>${raw(icon('chevron-down', 14))}</button>
    </header>
    <nav class="rail" aria-label="Pinned tools"></nav>
    <main class="main" id="main" tabindex="-1"></main>
  </div>`);
  root.append(app);

  app.querySelector('.topbar').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tb]');
    if (!b) return;
    ({ company: companyMenu, project: projectMenu, tools: toolMenu, search: () => openPalette(), notes: notesMenu,
      me: userMenu, help: helpMenu, demo: demoInfo })[b.dataset.tb]?.(b);
  });
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openPalette(); }
    if (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]')) { e.preventDefault(); openPalette(); }
  });
  // Drag pinned tools into any order (bound once to the rail; the list inside is redrawn freely).
  sortable(app.querySelector('.rail'), { items: '[data-pins] .rail-item', onEnd: (ids) => setPref('rail:pins', ids) });
  listen('prefs', ({ key }) => { if (key === 'rail:pins') renderRail(); });
  listen('projects', () => updateShell());
  loadNotifications();
  return app;
}

/** Called on every route change: update labels and the active rail item. */
export function updateShell() {
  const r = parseRoute();
  const p = r.name === 'project' ? project(r.pid) : null;
  const t = tool(r.tool);
  $('[data-slot=project]').innerHTML = p ? `<span class="num">${esc(p.number)}</span>${esc(p.name)}` : 'Select a project';
  $('[data-slot=tool]').textContent = t ? t.name : 'Portfolio';
  if (p) setPref('last:project', p.id);
  renderRail();
}

// ============================================================================ rail
function renderRail() {
  const rail = $('.rail');
  if (!rail) return;
  const r = parseRoute();
  const pid = currentPid();
  const p = project(pid);
  const pinned = pins();
  const item = (t, href, isPin) => html`<a class="rail-item ${r.tool === t.id ? 'active' : ''}" href="${t.status === 'live' && t.permission !== 'none' ? href : '#'}"
      data-tool="${t.id}" data-id="${t.id}" ${getPref('rail:collapsed', false) ? raw(`data-tip="${esc(t.name)}" data-tip-pos="right"`) : ''}>
      ${raw(icon(t.icon, 18))}<span class="ellipsis">${t.name}</span>
      ${t.status !== 'live' ? raw('<i class="uc-dot" title="Under construction"></i>') : isPin ? raw(`<span class="grip">${icon('grip-vertical', 14)}</span>`) : ''}</a>`;
  rail.innerHTML = String(html`
    <div class="rail-scroll">
      <div class="rail-section">
        <div class="rail-title">${raw(icon('pin', 13))}<span>${p ? `Pinned for ${p.number}` : 'Pinned tools'}</span></div>
        <div class="rail-list" data-pins>${pinned.map((id) => item(tool(id), toolHref(tool(id), pid), true))}</div>
        ${!state.projects.length ? html`<div class="rail-empty">No projects yet, so project tools have nothing to show.</div>`
          : pinned.length ? '' : html`<div class="rail-empty">Star tools in the Tools menu to pin them here.</div>`}
        <button class="rail-item" data-act="add" style="color:var(--muted)">${raw(icon('plus', 18))}<span>All tools</span></button>
      </div>
      <div class="rail-section">
        <div class="rail-title">${raw(icon('building-2', 13))}<span>Company</span></div>
        <div class="rail-list">${COMPANY_TOOLS.map(tool).filter((t) => t && t.permission !== 'none').map((t) => item(t, toolHref(t), false))}</div>
      </div>
    </div>
    <div class="rail-foot">
      <button class="rail-item" data-act="collapse">${raw(icon(getPref('rail:collapsed', false) ? 'panel-left-open' : 'panel-left-close', 18))}<span>Collapse</span></button>
    </div>`);
  rail.querySelector('[data-act=add]').addEventListener('click', () => toolMenu($('[data-tb=tools]')));
  rail.querySelector('[data-act=collapse]').addEventListener('click', () => {
    const v = !getPref('rail:collapsed', false);
    setPref('rail:collapsed', v);
    $('.app').classList.toggle('rail-collapsed', v);
    renderRail();
  });
  rail.querySelectorAll('.rail-item[data-tool]').forEach((a) => a.addEventListener('click', (e) => {
    const t = tool(a.dataset.tool);
    if (t.status !== 'live' || t.permission === 'none' || (t.scope === 'project' && !state.projects.length)) { e.preventDefault(); openTool(t); }
  }));
}

// ============================================================================ menus
function companyMenu(anchor) {
  menu(anchor, [
    { head: '<b>Ajax Building Company</b><span class="small muted">An STO Building Group company</span>' },
    ...COMPANY_TOOLS.map(tool).filter((t) => t && t.permission !== 'none').map((t) => ({ label: t.name, icon: t.icon, onClick: () => openTool(t) })),
    { sep: true },
    { label: 'Company settings', icon: 'settings', onClick: () => underConstruction('Company settings', { note: 'Offices, cost code library, calendars and holidays. Not yet implemented.' }) },
  ]);
}

/** The project switcher drop-down: search your projects and jump to the same tool on another one. */
function projectMenu(anchor) {
  popover(anchor, (node, close) => {
    node.classList.add('pswitch');
    const cur = parseRoute().pid;
    node.innerHTML = String(html`<div class="pswitch-search"><div class="search-box">${raw(icon('search', 15))}<input class="input" placeholder="Find a project by number, name or city" aria-label="Find a project"></div></div>
      <div class="pswitch-list"></div>
      <div class="pswitch-foot"><button class="menu-item" data-act="all">${raw(icon('layout-grid', 16))}View portfolio</button>
        ${state.user.role === 'admin' ? html`<button class="menu-item" data-act="add">${raw(icon('plus', 16))}Add a project</button>` : ''}</div>`);
    const list = node.querySelector('.pswitch-list');
    let hi = 0, shown = [];
    const draw = (q = '') => {
      shown = state.projects.filter((p) => `${p.number} ${p.name} ${p.city} ${p.client}`.toLowerCase().includes(q.toLowerCase()));
      hi = Math.min(hi, Math.max(shown.length - 1, 0));
      list.innerHTML = shown.length ? String(html`${shown.map((p, i) => html`<button class="pswitch-opt ${p.id === cur ? 'cur' : ''} ${i === hi ? 'hi' : ''}" data-pid="${p.id}">
          <span class="dot ${healthDot(p)}" title="${p.health.status}"></span><span class="num">${p.number}</span>
          <span class="grow" style="min-width:0"><div class="nm">${p.name}</div><small>${p.city}, ${p.state}</small></span>
          <small>${p.stage}</small></button>`)}`) : '<div class="empty small">No project matches.</div>';
    };
    draw();
    const input = node.querySelector('input');
    input.focus();
    input.addEventListener('input', () => { hi = 0; draw(input.value); });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { hi = Math.min(hi + 1, shown.length - 1); draw(input.value); e.preventDefault(); }
      if (e.key === 'ArrowUp') { hi = Math.max(hi - 1, 0); draw(input.value); e.preventDefault(); }
      if (e.key === 'Enter' && shown[hi]) { close(); switchProject(shown[hi].id); }
    });
    list.addEventListener('click', (e) => { const b = e.target.closest('[data-pid]'); if (b) { close(); switchProject(Number(b.dataset.pid)); } });
    node.querySelector('[data-act=all]').addEventListener('click', () => { close(); go('#/portfolio'); });
    node.querySelector('[data-act=add]')?.addEventListener('click', () => { close(); addProjectDialog(); });
  });
}

/** Keep the same tool when switching projects (Procore does this too). */
function switchProject(pid) {
  const r = parseRoute();
  const t = r.name === 'project' ? tool(r.tool) : null;
  go(projectLink(pid, t && t.status === 'live' && t.permission !== 'none' ? t.id : 'home'));
}

/** The coloured dot for a project's health: green on track, amber at risk, red behind. */
export const healthDot = (p) => ({ 'On track': 'dot-ok', 'At risk': 'dot-warn', Behind: 'dot-crit' })[p.health?.status] || '';

/** The Tools drop-down: every tool by group, with live ones first and an option to show the ones you can't open. */
function toolMenu(anchor) {
  popover(anchor, (node, close) => {
    node.classList.add('toolmenu');
    const r = parseRoute();
    let showAll = getPref('tools:showLocked', false);
    const draw = (q = '') => {
      const pinned = new Set(pins());
      const cats = state.categories.map((cat) => {
        const items = state.tools.filter((t) => t.category === cat && (showAll || t.permission !== 'none')
          && (!q || `${t.name} ${t.blurb}`.toLowerCase().includes(q.toLowerCase())));
        if (!items.length) return '';
        return html`<div class="toolcat"><h4>${cat}</h4>${items.map((t) => html`
          <button class="toolbtn ${r.tool === t.id ? 'cur' : ''} ${t.permission === 'none' ? 'locked' : ''}" data-tool="${t.id}" title="${t.blurb}">
            ${raw(icon(t.permission === 'none' ? 'lock' : t.icon, 17))}<span class="ellipsis">${t.name}</span>
            ${t.status !== 'live' ? raw('<i class="uc" title="Under construction"></i>') : ''}
            ${t.scope === 'project' && t.permission !== 'none' ? html`<span class="star ${pinned.has(t.id) ? 'on' : ''}" data-star="${t.id}" role="button" aria-label="Pin ${t.name}" title="${pinned.has(t.id) ? 'Unpin from rail' : 'Pin to rail'}">${raw(icon('star', 15))}</span>` : ''}
          </button>`)}</div>`;
      });
      node.querySelector('.toolmenu-body').innerHTML = String(html`${cats}`);
    };
    node.innerHTML = String(html`<div class="toolmenu-head"><div class="search-box" style="width:280px">${raw(icon('search', 15))}<input class="input" placeholder="Find a tool" aria-label="Find a tool"></div>
      <label class="row small muted right" style="gap:6px;cursor:pointer"><input type="checkbox" data-act="all" ${showAll ? 'checked' : ''}>Show tools I can't open</label></div>
      <div class="toolmenu-body"></div>`);
    draw();
    const input = node.querySelector('input');
    input.focus();
    input.addEventListener('input', () => draw(input.value));
    node.querySelector('[data-act=all]').addEventListener('change', (e) => { showAll = e.target.checked; setPref('tools:showLocked', showAll); draw(input.value); });
    node.querySelector('.toolmenu-body').addEventListener('click', (e) => {
      const star = e.target.closest('[data-star]');
      if (star) {
        e.stopPropagation();
        const id = star.dataset.star;
        const cur = pins();
        setPref('rail:pins', cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]);
        draw(input.value);
        return;
      }
      const b = e.target.closest('[data-tool]');
      if (b) { close(); openTool(tool(b.dataset.tool)); }
    });
  });
}

/** Your account menu: your name and role, dark/light theme, compact or comfortable rows, reset pinned tools, and sign out. */
function userMenu(anchor) {
  const theme = getPref('theme', 'light');
  menu(anchor, [
    { head: html`<b>${state.user.name}</b><span class="small muted">${state.user.title}</span><div style="margin-top:6px"><span class="pill pill-info plain">${state.user.role_label}</span></div>` },
    { label: theme === 'dark' ? 'Light theme' : 'Dark theme', icon: theme === 'dark' ? 'sun' : 'moon', onClick: () => { setPref('theme', theme === 'dark' ? 'light' : 'dark'); applyLookPrefs(); } },
    { label: getPref('density', 'comfortable') === 'compact' ? 'Comfortable rows' : 'Compact rows', icon: 'sliders-horizontal', onClick: () => { setPref('density', getPref('density', 'comfortable') === 'compact' ? 'comfortable' : 'compact'); applyLookPrefs(); } },
    { label: 'Reset pinned tools', icon: 'rotate-ccw', onClick: () => setPref('rail:pins', DEFAULT_PINS[state.user.role] || DEFAULT_PINS.viewer) },
    { label: 'Profile & notifications', icon: 'settings', onClick: () => underConstruction('Profile & notification settings') },
    { sep: true },
    ...(window.AjaxOSPreview ? [{ label: 'Reset demo data', icon: 'rotate-ccw', onClick: resetPreview }] : []),
    { label: 'Sign out', icon: 'log-out', onClick: async () => { await api.post('/api/auth/logout'); window.dispatchEvent(new CustomEvent('ajaxos:signed-out')); } },
  ], { align: 'right' });
}

/** Browser preview only: wipe this browser's copy of the demo database and start over. */
async function resetPreview() {
  const { confirmDialog } = await import('../ui/overlay.js');
  if (await confirmDialog({ title: 'Reset demo data?', message: 'Every change you made in this browser preview is deleted and the demo projects are rebuilt.', confirm: 'Reset', danger: true })) {
    window.AjaxOSPreview.reset();
  }
}

/** The ? menu: the CheatSheet (opened at the chapter for the page you're on) and the future training center. */
function helpMenu(anchor) {
  const here = parseRoute().tool;
  menu(anchor, [
    { label: 'How this page works', icon: 'book-marked', onClick: () => go(`#/c/cheatsheet${here && here !== 'cheatsheet' ? `?tool=${here}` : ''}`) },
    { label: 'CheatSheet contents', icon: 'list-tree', onClick: () => go('#/c/cheatsheet') },
    { sep: true },
    { label: 'Help & training center', icon: 'circle-help', onClick: () => underConstruction('Help & training center', { note: 'Guides, short videos and a way to report a problem. Not yet implemented.' }) },
  ]);
}

/** Explain what you're looking at: the browser preview (everything runs in this tab) or the server's demo data. */
function demoInfo() {
  if (window.AjaxOSPreview) {
    openModal({
      title: 'This is the browser preview',
      body: html`<p style="margin-bottom:10px">AjaxOS is running entirely inside this browser tab: the same Python code as the real server, with made-up demo projects. Nothing is installed and nothing is sent anywhere.</p>
        <p class="muted">${window.AjaxOSPreview.persistent ? 'Your changes are saved in this browser only. Other people opening the link get their own copy.' : "This browser won't let the page save, so changes reset when you reload."}</p>`,
      actions: [{ label: 'Reset demo data', kind: 'ghost', onClick: () => { resetPreview(); } }, { label: 'Got it', kind: 'primary' }],
    });
    return;
  }
  const modes = state.app.connectors;
  openModal({
    title: 'You are looking at demo data',
    body: html`<p style="margin-bottom:12px">Every project, person and number on screen is made up, so the site can be tried before the real systems are connected.</p>
      <div class="col" style="gap:6px">${Object.entries(modes).map(([k, m]) => html`<div class="row"><span class="dot ${m === 'live' ? 'dot-ok' : 'dot-warn'}"></span><b style="width:110px">${sourceLabel(k)}</b><span class="muted">${m === 'live' ? 'Connected' : m === 'demo' ? 'Demo data' : 'Not connected'}</span></div>`)}</div>`,
    actions: [
      ...(can('integrations', 'admin') ? [{ label: 'Open Integrations', kind: 'ghost', onClick: () => go('#/c/integrations') }] : []),
      { label: 'Got it', kind: 'primary' },
    ],
  });
}

// ============================================================================ notifications
let notes = [];
/** Fetch your notifications and update the red count on the bell. */
async function loadNotifications() {
  try { notes = await api.get('/api/notifications'); } catch { notes = []; }
  const unread = notes.filter((n) => !n.read).length;
  const badge = $('[data-slot=badge]');
  badge.textContent = unread;
  badge.classList.toggle('hidden', !unread);
}

/** The notifications drop-down: newest first, click one to open what it's about, or mark all read. */
function notesMenu(anchor) {
  popover(anchor, (node, close) => {
    node.classList.add('notes');
    node.innerHTML = String(html`<div class="menu-head row" style="margin:0;padding:12px 14px"><b class="grow">Notifications</b>
        <button class="btn btn-ghost btn-sm" data-act="all">Mark all read</button></div>
      <div style="padding:4px">${notes.length ? notes.map((n) => html`<div class="note ${n.read ? 'read' : ''}" data-id="${n.id}" data-link="${n.link}">
          <span class="dot ${n.kind === 'warning' ? 'dot-warn' : n.kind === 'success' ? 'dot-ok' : 'dot-ajax'}"></span>
          <div class="grow"><b>${n.title}</b><div class="small">${n.body}</div><small>${timeAgo(n.created_at)}</small></div></div>`)
        : html`<div class="empty small">${raw(icon('bell', 24))}You're all caught up.</div>`}</div>`);
    node.addEventListener('click', async (e) => {
      if (e.target.closest('[data-act=all]')) { await api.post('/api/notifications/read-all'); await loadNotifications(); close(); return; }
      const n = e.target.closest('.note');
      if (!n) return;
      close();
      api.post(`/api/notifications/${n.dataset.id}/read`).then(loadNotifications);
      if (n.dataset.link) go(n.dataset.link);
    });
  }, { align: 'right' });
}

// ============================================================================ command palette (Ctrl+K)
export function openPalette() {
  closePopover();
  if (document.querySelector('.palette')) return;
  const overlay = el(html`<div class="overlay" role="presentation"><div class="palette" role="dialog" aria-label="Search">
      <div class="palette-input">${raw(icon('search', 18))}<input placeholder="Jump to a project, tool, RFI, submittal, activity or company" aria-label="Search"></div>
      <div class="palette-list"></div>
      <div class="palette-foot"><span>Up / Down to move</span><span>Enter to open</span><span>Esc to close</span></div></div></div>`);
  document.body.append(overlay);
  const input = overlay.querySelector('input');
  const list = overlay.querySelector('.palette-list');
  let items = [], hi = 0, remote = [];
  const pid = currentPid();
  const close = () => { overlay.remove(); document.removeEventListener('keydown', keys, true); };
  overlay.addEventListener('mousedown', (e) => e.target === overlay && close());

  const local = (q) => {
    const ql = q.toLowerCase();
    const tools = state.tools.filter((t) => t.permission !== 'none' && (!q || t.name.toLowerCase().includes(ql)))
      .map((t) => ({ group: 'Tools', title: t.name, sub: t.status === 'live' ? t.category : 'Under construction', icon: t.icon, run: () => openTool(t, pid) }));
    const projects = state.projects.filter((p) => !q || `${p.number} ${p.name} ${p.city}`.toLowerCase().includes(ql))
      .map((p) => ({ group: 'Projects', title: `${p.number} ${p.name}`, sub: `${p.city}, ${p.state}`, icon: 'building-2', run: () => go(projectLink(p.id, 'home')) }));
    const actions = [
      { title: 'Toggle dark theme', icon: 'moon', run: () => { setPref('theme', getPref('theme', 'light') === 'dark' ? 'light' : 'dark'); applyLookPrefs(); } },
      { title: 'Customize project dashboard', icon: 'layout-dashboard', run: () => go(projectLink(pid, 'home', { customize: 1 })) },
      ...(can('rfis', 'write') ? [{ title: 'Create an RFI', icon: 'plus', run: () => go(projectLink(pid, 'rfis', { new: 1 })) }] : []),
      ...(can('daily_log', 'write') ? [{ title: "Open today's daily log", icon: 'notebook-pen', run: () => go(projectLink(pid, 'daily_log')) }] : []),
      ...(can('deliveries', 'write') ? [{ title: 'Book a delivery', icon: 'truck', run: () => go(projectLink(pid, 'deliveries', { new: 1 })) }] : []),
    ].filter((a) => !q || a.title.toLowerCase().includes(ql)).map((a) => ({ ...a, group: 'Actions' }));
    return q ? [...projects.slice(0, 5), ...tools.slice(0, 6), ...actions] : [...actions, ...projects.slice(0, 5), ...tools.slice(0, 8)];
  };
  const kindIcon = { project: 'building-2', submittal: 'file-check', rfi: 'message-circle-question', activity: 'chart-gantt', company: 'contact' };
  const draw = () => {
    const q = input.value.trim();
    items = [...local(q), ...remote.filter((r) => r.kind !== 'project').map((r) => ({ group: 'Records', title: r.title, sub: r.subtitle, icon: kindIcon[r.kind], run: () => go(r.link) }))];
    hi = Math.min(hi, Math.max(items.length - 1, 0));
    let last = '';
    list.innerHTML = items.length ? items.map((it, i) => {
      const g = it.group !== last ? `<div class="palette-group">${esc(it.group)}</div>` : '';
      last = it.group;
      return `${g}<div class="palette-opt ${i === hi ? 'hi' : ''}" data-i="${i}">${icon(it.icon || 'circle-dot', 17)}<span class="ellipsis">${esc(it.title)}</span><small>${esc(it.sub || '')}</small></div>`;
    }).join('') : `<div class="empty small">Nothing found for "${esc(q)}".</div>`;
    list.querySelector('.hi')?.scrollIntoView({ block: 'nearest' });
  };
  const fetchRemote = debounce(async () => {
    const q = input.value.trim();
    if (q.length < 2) { remote = []; draw(); return; }
    try { remote = (await api.get(`/api/search?q=${encodeURIComponent(q)}`)).results; } catch { remote = []; }
    if (input.value.trim() === q) draw();
  }, 180);
  const keys = (e) => {
    if (e.key === 'Escape') { e.stopPropagation(); close(); }
    if (e.key === 'ArrowDown') { hi = Math.min(hi + 1, items.length - 1); draw(); e.preventDefault(); }
    if (e.key === 'ArrowUp') { hi = Math.max(hi - 1, 0); draw(); e.preventDefault(); }
    if (e.key === 'Enter' && items[hi]) { e.preventDefault(); const it = items[hi]; close(); it.run(); }
  };
  document.addEventListener('keydown', keys, true);
  input.addEventListener('input', () => { hi = 0; draw(); fetchRemote(); });
  list.addEventListener('mousemove', (e) => { const o = e.target.closest('[data-i]'); if (o && Number(o.dataset.i) !== hi) { hi = Number(o.dataset.i); list.querySelectorAll('.palette-opt').forEach((x, i) => x.classList.toggle('hi', i === hi)); } });
  list.addEventListener('click', (e) => { const o = e.target.closest('[data-i]'); if (o) { const it = items[Number(o.dataset.i)]; close(); it.run(); } });
  draw();
  input.focus();
}
