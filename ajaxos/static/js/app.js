// ============================================================================
// app.js - the starting point of the website.
//
// ELI5: when the page opens, this file
//   1. asks the server "is anyone signed in?" - if not, shows the sign-in page;
//   2. loads the user's tools, projects and preferences;
//   3. draws the shell (top bar + rail);
//   4. listens to the address bar and loads the right page module each time it
//      changes. Page modules live in /static/js/views/ and are only downloaded the
//      first time they're needed, so the site starts fast.
// ============================================================================

import { api } from './core/api.js';
import { mount } from './core/dom.js';
import { go, parseRoute } from './core/router.js';
import { loadSession, project, state, tool } from './core/store.js';
import { errorBox, loading, noAccess, noProjects } from './shell/page.js';
import { addProjectDialog, buildShell, openTool, updateShell } from './shell/shell.js';
import { closeDrawer, closePopover, underConstruction } from './ui/overlay.js';

// Which module draws which tool. [file in /views, exported function]
const VIEWS = {
  portfolio: ['portfolio', 'render'],
  home: ['home', 'render'],
  schedule: ['schedule', 'render'],
  lookahead: ['lookahead', 'render'],
  submittals: ['submittals', 'render'],
  rfis: ['rfis', 'render'],
  submittal_health: ['submittal_health', 'render'],
  scorecard: ['scorecard', 'render'],
  daily_log: ['daily_log', 'render'],
  deliveries: ['deliveries', 'render'],
  inspections: ['inspections', 'render'],
  budget: ['financials', 'renderBudget'],
  change_orders: ['financials', 'renderChangeOrders'],
  billing: ['financials', 'renderBilling'],
  underbilling: ['underbilling', 'render'],
  cmic_data: ['cmic_data', 'render'],
  cmic_mine: ['cmic_mine', 'render'],
  cheatsheet: ['cheatsheet', 'render'],
  status_report: ['status_report', 'render'],
  directory: ['directory', 'renderProject'],
  company_directory: ['directory', 'renderCompany'],
  ahj_directory: ['ahj', 'render'],
  integrations: ['admin', 'renderIntegrations'],
  users: ['admin', 'renderUsers'],
};

const root = document.getElementById('root');
let shellBuilt = false;
let cleanup = null;
let renderSeq = 0;

/**
 * Start the website: hook up the Under Construction buttons and the 'signed out' signal, load who you are, then draw the
 * page for the current address (or the sign-in screen).
 */
async function boot() {
  // Any element with data-uc="..." opens the Under Construction popup, and any [data-add-project] button opens Add a
  // project (admins; e.g. on the "No projects yet" page). One listener for the whole site.
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-uc]');
    if (b) { e.preventDefault(); underConstruction(b.dataset.uc, { note: b.dataset.ucNote, source: b.dataset.ucSource }); }
    const add = e.target.closest('[data-add-project]');
    if (add) { add.closest('.overlay')?.querySelector('[data-close]')?.click(); addProjectDialog(); }
  });
  // Signed out (by the menu, or because the session expired): forget who was here and show the sign-in page.
  window.addEventListener('ajaxos:signed-out', () => {
    state.user = null;
    shellBuilt = false;
    cleanup?.();
    cleanup = null;
    if (parseRoute().name !== 'login') go('#/login'); else showLogin();
  });
  window.addEventListener('hashchange', route);
  try {
    await loadSession();
  } catch {
    showLogin();
    return;
  }
  route();
}

/** Show the sign-in screen; once someone signs in, load their session and go to their start page. */
async function showLogin() {
  shellBuilt = false;
  const { render } = await import('./views/login.js');
  render(root, async () => {
    await loadSession();
    if (parseRoute().name === 'login') location.hash = '#/portfolio';
    else route();
  });
}

/**
 * Draw the page for the address in the bar (#/p/12/submittals...): check the tool exists and you may open it, load its
 * view module, and hand it the page.
 */
async function route() {
  const r = parseRoute();
  closePopover();
  closeDrawer();
  if (r.name === 'login') { if (state.user) { go('#/portfolio'); return; } showLogin(); return; }
  if (!state.user) { try { await loadSession(); } catch { go('#/login'); return; } }
  if (!shellBuilt) { buildShell(root); shellBuilt = true; }
  updateShell();

  const main = document.getElementById('main');
  const toolId = r.tool;
  const t = tool(toolId);
  const p = r.name === 'project' ? project(r.pid) : null;
  if ((r.name === 'project' || t?.scope === 'project') && !state.projects.length) { mount(main, noProjects()); return; }
  if (r.name === 'project' && !p) { mount(main, errorBox(new Error("That project doesn't exist or you're not on its team."))); return; }
  if (!t) { go('#/portfolio'); return; }
  if (t.permission === 'none') { mount(main, noAccess(t, state.user.role_label, p ? `#/p/${p.id}/home` : '#/portfolio')); return; }
  if (t.scope === 'project' && !p) { go(`#/p/${state.projects[0].id}/${t.id}`); return; }

  cleanup?.();
  cleanup = null;
  const seq = ++renderSeq;
  mount(main, loading());
  main.scrollTop = 0;
  try {
    const [file, fn] = t.status === 'live' && VIEWS[toolId] ? VIEWS[toolId] : ['construction', 'render'];
    const mod = await import(`./views/${file}.js`);
    if (seq !== renderSeq) return; // the user already clicked somewhere else
    const ctx = { main, route: r, project: p, toolId, tool: t, isCurrent: () => seq === renderSeq };
    cleanup = (await mod[fn](ctx)) || null;
    document.title = `${t.name}${p ? ` – ${p.number}` : ''} · AjaxOS`;
  } catch (err) {
    console.error(err);
    if (seq === renderSeq) mount(main, errorBox(err));
  }
}

// Expose for quick debugging in the browser console: AjaxOS.state, AjaxOS.api, AjaxOS.openTool('safety')
window.AjaxOS = { state, api, openTool: (id) => openTool(tool(id)) };

boot();
