// ============================================================================
// Router: turns the address after "#" into "which page to show".
//
// ELI5: the whole website is one HTML page. When you click a link like
// #/p/1/submittals, nothing is downloaded - the router reads the address and asks
// the right page module to draw itself. Back/forward buttons work for free.
//
// Address shapes:
//   #/login
//   #/portfolio                 company home
//   #/c/<tool>                  a company-wide tool (underbilling, integrations...)
//   #/p/<projectId>/<tool>      a project tool (home, schedule, submittals...)
//   ...?open=12&date=2026-12-01 optional extras (query)
// ============================================================================

/** Read the address after # into {name, pid, tool, query}: e.g. '#/p/12/rfis?id=4' -> project 12, tool rfis, query id=4. */
export function parseRoute(hash = location.hash) {
  const [path, qs] = hash.replace(/^#\/?/, '').split('?');
  const parts = path.split('/').filter(Boolean);
  const query = Object.fromEntries(new URLSearchParams(qs || ''));
  if (parts[0] === 'login') return { name: 'login', query };
  if (parts[0] === 'p' && parts[1]) return { name: 'project', pid: Number(parts[1]), tool: parts[2] || 'home', query };
  if (parts[0] === 'c' && parts[1]) return { name: 'company', tool: parts[1], query };
  return { name: 'company', tool: 'portfolio', query };
}

/** Go to an address in the app (and redraw even if you're already there). */
export function go(hash) {
  if (location.hash === hash) window.dispatchEvent(new HashChangeEvent('hashchange'));
  else location.hash = hash;
}

/** Change only the ?query part (e.g. which item is open) without redrawing the page. */
export function setQuery(updates) {
  const r = parseRoute();
  const q = { ...r.query, ...updates };
  Object.keys(q).forEach((k) => (q[k] === null || q[k] === undefined || q[k] === '') && delete q[k]);
  const base = location.hash.split('?')[0];
  const qs = new URLSearchParams(q).toString();
  history.replaceState(null, '', `${base}${qs ? `?${qs}` : ''}`);
}

/** The address of a tool inside a project, e.g. projectLink(12, 'rfis') -> '#/p/12/rfis'. */
export const projectLink = (pid, toolId, query) => `#/p/${pid}/${toolId}${query ? `?${new URLSearchParams(query)}` : ''}`;
/** The address of a company-wide tool, e.g. '#/c/underbilling'. */
export const companyLink = (toolId) => (toolId === 'portfolio' ? '#/portfolio' : `#/c/${toolId}`);
