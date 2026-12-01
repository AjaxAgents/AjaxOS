// ============================================================================
// Browser preview boot: start Python in this tab, load AjaxOS into it, then
// start the normal website.
//
// ELI5: this is the "no install" version of AjaxOS. Instead of a server, the
// page downloads Python for the browser (Pyodide, about 17 MB, cached after the
// first visit), writes the AjaxOS code into it, builds the demo database, and
// then runs exactly the same website files as the real server uses. Every click
// that would normally call the server calls the Python running right here
// instead (see bridge.py and the AjaxOSPreview hook in static/js/core/api.js).
//
// Where Python comes from is set in manifest.json by scripts/build_preview.py:
// the official Pyodide CDN, or a copy bundled next to this page.
// ============================================================================

const $ = (s) => document.querySelector(s);
const say = (text) => { $('#boot-step').textContent = text; };
const fmtMB = (b) => `${(b / 1048576).toFixed(1)} MB`;

const manifest = await (await fetch('manifest.json')).json();
const BASE = new URL(manifest.pyodide_base, location.href).href;

// ---- progress: count bytes as they arrive ---------------------------------------------------
// fetch() is wrapped while booting so the bar shows real bytes received. Responses are passed
// through unchanged (same status and headers), just counted on the way.
let received = 0;
const bar = $('#boot-bar > span');
const realFetch = window.fetch.bind(window);
function tick(n) {
  received += n;
  bar.style.width = `${Math.min(99, (received / manifest.total_bytes) * 100)}%`;
  $('#boot-bytes').textContent = `${fmtMB(Math.min(received, manifest.total_bytes))} of ${fmtMB(manifest.total_bytes)}`;
}
window.fetch = async (input, init) => {
  const res = await realFetch(input, init);
  if (!res.ok || !res.body) return res;
  const reader = res.body.getReader();
  const counted = new ReadableStream({
    async pull(controller) {
      const { done, value } = await reader.read();
      if (done) { controller.close(); return; }
      tick(value.byteLength);
      controller.enqueue(value);
    },
  });
  return new Response(counted, { status: res.status, statusText: res.statusText, headers: res.headers });
};

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = resolve;
    s.onerror = () => reject(new Error("Couldn't download Python for the browser. Your network may block cdn.jsdelivr.net."));
    document.head.append(s);
  });
}

async function boot() {
  say('Downloading Python for the browser (first visit only)…');
  await loadScript(`${BASE}pyodide.js`);
  const py = await window.loadPyodide({ indexURL: BASE });

  say('Loading FastAPI, Pydantic and SQLAlchemy…');
  await py.loadPackage(['fastapi', 'sqlalchemy', 'pydantic'], { messageCallback: () => {} });

  say('Loading AjaxOS…');
  const app = await (await window.fetch('app.json')).json();
  const root = '/home/pyodide/app';
  for (const [path, source] of Object.entries(app.files)) {
    const full = `${root}/${path}`;
    py.FS.mkdirTree(full.slice(0, full.lastIndexOf('/')));
    py.FS.writeFile(full, source);
  }
  py.runPython(`import sys; sys.path.insert(0, '${root}')`);

  // Keep the demo database in this browser between visits, when the browser allows it.
  py.FS.mkdirTree('/persist');
  let persistent = false;
  try {
    py.FS.mount(py.FS.filesystems.IDBFS, {}, '/persist');
    await new Promise((ok, fail) => py.FS.syncfs(true, (e) => (e ? fail(e) : ok())));
    persistent = true;
  } catch (err) { console.warn('Browser storage unavailable; the preview will reset on reload.', err); }

  say('Building the demo projects (first visit takes a few seconds)…');
  const bridge = py.pyimport('ajaxos_preview_bridge');
  const state = bridge.start();
  bar.style.width = '100%';

  let saveTimer = null;
  const save = () => {
    if (!persistent) return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => py.FS.syncfs(false, () => {}), 400);
  };

  window.AjaxOSPreview = {
    persistent,
    async request(method, path, body) {
      const out = JSON.parse(await bridge.request(method, path, body));
      if (method !== 'GET') save();
      return out;
    },
    /** Forget every change and rebuild the demo data. */
    async reset() {
      for (const f of ['ajaxos.db', 'ajaxos.db-wal', 'ajaxos.db-shm', 'ajaxos.db-journal']) {
        try { py.FS.unlink(`/persist/${f}`); } catch { /* not there */ }
      }
      if (persistent) await new Promise((ok) => py.FS.syncfs(false, () => ok()));
      location.hash = '';
      location.reload();
    },
  };
  window.fetch = realFetch;
  console.info(`AjaxOS preview ready (${state} database, ${persistent ? 'saved in this browser' : 'memory only'}).`);
  $('#boot').remove();
  await import('./static/js/app.js');
}

boot().catch((err) => {
  console.error(err);
  window.fetch = realFetch;
  $('#boot').classList.add('failed');
  say(err.message || String(err));
  $('#boot-help').hidden = false;
});
