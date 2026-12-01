// ============================================================================
// API client: the one place the website talks to the server.
//
// ELI5: every page calls api.get('/api/projects') instead of fetch(...) directly.
// That way the "please sign in again" handling, the safety header and the error
// messages are written once, here.
// ============================================================================

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

async function request(method, path, body) {
  const opts = { method, headers: { 'X-AjaxOS': '1' }, credentials: 'same-origin' };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, opts);
  } catch {
    throw new ApiError("Can't reach the AjaxOS server. Check your connection and try again.", 0);
  }
  if (res.status === 401 && !path.startsWith('/api/auth/')) {
    window.dispatchEvent(new CustomEvent('ajaxos:signed-out'));
  }
  const data = res.headers.get('content-type')?.includes('json') ? await res.json() : await res.text();
  if (!res.ok) {
    const detail = typeof data === 'object' ? data.detail : data;
    const msg = Array.isArray(detail) ? detail.map((d) => d.msg).join('; ') : detail || `Request failed (${res.status})`;
    throw new ApiError(msg, res.status);
  }
  return data;
}

export const api = {
  get: (p) => request('GET', p),
  post: (p, b = {}) => request('POST', p, b),
  put: (p, b = {}) => request('PUT', p, b),
  patch: (p, b = {}) => request('PATCH', p, b),
  del: (p) => request('DELETE', p),
};
