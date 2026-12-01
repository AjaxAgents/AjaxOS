// ============================================================================
// Store: what the website remembers while it's open.
//
// ELI5: a shared notebook every page can read - who's signed in, which tools they
// can use, the project list, and their saved preferences. Preferences are saved to
// the server (so they follow you to another computer) a moment after you change
// them, and kept in the browser too so pages load instantly.
// ============================================================================

import { api } from './api.js';

export const state = {
  user: null,
  app: null,          // { version, demo_mode, connectors }
  tools: [],          // every tool, each with this user's permission
  toolsById: {},
  categories: [],
  projects: [],
  prefs: {},
};

// --- tiny event bus: emit('prefs', ...) / listen('prefs', fn) -------------------
const listeners = {};
export function listen(name, fn) { (listeners[name] ||= new Set()).add(fn); return () => listeners[name].delete(fn); }
export function emit(name, data) { listeners[name]?.forEach((fn) => fn(data)); }

export async function loadSession() {
  const user = await api.get('/api/auth/me'); // fails fast (401) when nobody is signed in
  const [app, tools, projects, prefs] = await Promise.all([
    api.get('/api/meta/app'), api.get('/api/meta/tools'), api.get('/api/projects'), api.get('/api/prefs'),
  ]);
  Object.assign(state, { user, app, tools: tools.tools, categories: tools.categories, projects, prefs });
  state.toolsById = Object.fromEntries(tools.tools.map((t) => [t.id, t]));
  applyLookPrefs();
}

export async function refreshProjects() {
  state.projects = await api.get('/api/projects');
  emit('projects', state.projects);
}

export const project = (id) => state.projects.find((p) => p.id === Number(id));
export const tool = (id) => state.toolsById[id];
export const can = (toolId, level = 'read') => {
  const order = ['none', 'read', 'write', 'admin'];
  return order.indexOf(state.toolsById[toolId]?.permission || 'none') >= order.indexOf(level);
};

// --- preferences ------------------------------------------------------------------
const saveTimers = {};
export function getPref(key, fallback) {
  return key in state.prefs ? state.prefs[key] : fallback;
}
export function setPref(key, value) {
  state.prefs[key] = value;
  emit('prefs', { key, value });
  clearTimeout(saveTimers[key]);
  saveTimers[key] = setTimeout(() => api.put(`/api/prefs/${encodeURIComponent(key)}`, { value }).catch(() => {}), 400);
}
export function clearPref(key) {
  delete state.prefs[key];
  api.del(`/api/prefs/${encodeURIComponent(key)}`).catch(() => {});
}

/** Theme and density live on <html> so the CSS tokens switch everywhere at once. */
export function applyLookPrefs() {
  const theme = getPref('theme', 'light');
  document.documentElement.dataset.theme = theme;
  document.documentElement.dataset.density = getPref('density', 'comfortable');
  try { localStorage.setItem('ajaxos:theme', theme); } catch { /* storage may be blocked */ }
}
