// ============================================================================
// API client: the one place the website talks to the server.
//
// ELI5: every page calls api.get('/api/projects') instead of fetch(...) directly.
// That way the "please sign in again" handling, the safety header and the error
// messages are written once, here.
// ============================================================================

/** An error from the server, carrying its HTTP status (401 not signed in, 403 not allowed, 404 not found...). */
export class ApiError extends Error {
  /** Keep the server's message and status together. */
  constructor(message, status) { super(message); this.status = status; }
}

/**
 * Send one request to the AjaxOS API with the X-AjaxOS safety header and your session cookie, and return its JSON - or
 * throw an ApiError with the server's own message.
 */
async function request(method, path, body) {
  // In the browser preview build there is no server: the AjaxOS Python code runs inside this
  // page (see preview/boot.js), and requests are handed to it directly instead of over the network.
  if (window.AjaxOSPreview) return previewRequest(method, path, body);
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

/**
 * The browser-preview version of a request: hand it straight to the Python app running inside this page instead of over
 * the network.
 */
async function previewRequest(method, path, body) {
  const res = await window.AjaxOSPreview.request(method, path, body === undefined ? null : JSON.stringify(body));
  if (res.status === 401 && !path.startsWith('/api/auth/')) window.dispatchEvent(new CustomEvent('ajaxos:signed-out'));
  const data = res.json ? JSON.parse(res.body || 'null') : res.body;
  if (res.status >= 400) {
    const detail = data && typeof data === 'object' ? data.detail : data;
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
