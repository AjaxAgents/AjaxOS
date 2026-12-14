// ============================================================================
// Browser preview boot: start Python in this tab, load AjaxOS into it, then
// start the normal website.
//
// ELI5: this is the "no install" version of AjaxOS. Instead of a server, the
// page loads Python for the browser (Pyodide, cached after the first visit),
// writes the AjaxOS code into it, builds the demo database, and then runs
// exactly the same website files as the real server uses. Every click that
// would normally call the server calls the Python running right here instead
// (see bridge.py and the AjaxOSPreview hook in static/js/core/api.js).
//
// Each build carries a version stamp (manifest.app_version). The page loads its
// files with ?v=<stamp>, and the website's modules are fetched fresh whenever
// the stamp changes, so an update never runs half old, half new.
//
// Python's files normally come as .zip/.whl archives. Some hosts (claude.ai
// artifacts) won't serve archives, so the build stores each one unpacked (text
// as JSON, compiled parts as .wasm) and this file zips them back together in
// memory the moment Pyodide asks for them. Pyodide never knows the difference.
// ============================================================================

/** Find one element on the loading screen. */
const $ = (s) => document.querySelector(s);
/** Show what's happening under the progress bar. */
const say = (text) => { $('#boot-step').textContent = text; };
/** Bytes as '12.3 MB'. */
const fmtMB = (b) => `${(b / 1048576).toFixed(1)} MB`;

// ---- if anything gets blocked, say so on screen instead of waiting forever ------------------
const blocked = [];
document.addEventListener('securitypolicyviolation', (e) => {
  blocked.push(`${e.blockedURI || 'inline code'} (${e.violatedDirective})`);
});
/** Stop with a clear message (and which files were blocked, if any) instead of a frozen progress bar. */
function fail(message) {
  const help = $('#boot-help');
  $('#boot').classList.add('failed');
  say(message);
  help.textContent = blocked.length
    ? `This page's security settings blocked: ${blocked.slice(0, 3).join('; ')}.`
    : 'If this keeps happening, your network may be blocking part of the download.';
  help.hidden = false;
}

// A download that's refused or missing stops start-up at once (Pyodide itself would just wait).
let abort;
const aborted = new Promise((_, reject) => { abort = reject; });
aborted.catch(() => {});

// Always the current manifest (it names this build's version), never a cached one.
const manifest = await (await fetch('manifest.json', { cache: 'no-store' })).json();
const BASE = new URL(manifest.pyodide_base, location.href).href;

// ---- keep Python's files in this browser, so only the first visit downloads them ----------------
// Some hosts tell the browser not to cache, so the files go in the browser's Cache Storage too,
// under a name that changes with every build (old copies are deleted).
const CACHE = `ajaxos-python-${manifest.build}`;
let cache = null;
if (manifest.build && !/^https?:/.test(manifest.pyodide_base)) {
  try {
    cache = await caches.open(CACHE);
    for (const name of await caches.keys()) {
      if (name.startsWith('ajaxos-python-') && name !== CACHE) caches.delete(name);
    }
  } catch { cache = null; /* storage unavailable: just download every time */ }
}
/** Fetch a file, using the copy saved in the browser's cache when there is one - so the second visit starts in seconds. */
async function cachedFetch(input, init) {
  const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
  if (!cache || !url.startsWith(BASE)) return realFetch(input, init);
  const hit = await cache.match(url).catch(() => null);
  if (hit) return hit;
  const res = await realFetch(input, init);
  if (res.ok) cache.put(url, res.clone()).catch(() => {});
  return res;
}

// ---- progress: count bytes as they arrive -----------------------------------------------------
let received = 0;
let lastProgress = Date.now();
const bar = $('#boot-bar > span');
const realFetch = window.fetch.bind(window);
/** Move the progress bar forward by n bytes. */
function tick(n) {
  received += n;
  lastProgress = Date.now();
  bar.style.width = `${Math.min(99, (received / manifest.total_bytes) * 100)}%`;
  $('#boot-bytes').textContent = `${fmtMB(Math.min(received, manifest.total_bytes))} of ${fmtMB(manifest.total_bytes)}`;
}
/** Fetch a file while counting its bytes for the progress bar, with a clear error if the host refuses it. */
async function countedFetch(input, init) {
  const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
  const file = url.split('/').pop().split('?')[0];
  let res;
  try {
    res = await cachedFetch(input, init);
  } catch (err) {
    abort(new Error(`Couldn't download ${file}.`));
    throw err;
  }
  if (!res.ok) abort(new Error(`Couldn't download ${file} (error ${res.status}).`));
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
}

// ---- rebuilding archives: a tiny "store only" zip writer --------------------------------------
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
/** The checksum every file in a .zip needs (rebuilding archives in the browser). */
function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
/** entries: [{ name, data: Uint8Array }] -> a valid .zip (no compression) as a Blob. */
function makeZip(entries) {
  const enc = new TextEncoder();
  const parts = [];
  const central = [];
  let offset = 0;
  for (const e of entries) {
    const name = enc.encode(e.name);
    const crc = crc32(e.data);
    const size = e.data.length;
    const local = new DataView(new ArrayBuffer(30));
    local.setUint32(0, 0x04034b50, true); local.setUint16(4, 20, true); local.setUint16(6, 0x0800, true);
    local.setUint16(12, 0x21, true); local.setUint32(14, crc, true); local.setUint32(18, size, true);
    local.setUint32(22, size, true); local.setUint16(26, name.length, true);
    parts.push(new Uint8Array(local.buffer), name, e.data);
    const cd = new DataView(new ArrayBuffer(46));
    cd.setUint32(0, 0x02014b50, true); cd.setUint16(4, 20, true); cd.setUint16(6, 20, true); cd.setUint16(8, 0x0800, true);
    cd.setUint16(14, 0x21, true); cd.setUint32(16, crc, true); cd.setUint32(20, size, true); cd.setUint32(24, size, true);
    cd.setUint16(28, name.length, true); cd.setUint32(42, offset, true);
    central.push(new Uint8Array(cd.buffer), name);
    offset += 30 + name.length + size;
  }
  const cdSize = central.reduce((a, p) => a + p.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, entries.length, true); end.setUint16(10, entries.length, true);
  end.setUint32(12, cdSize, true); end.setUint32(16, offset, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)]);
}
/** Turn one unpacked archive (JSON of text files + .wasm files) back into the .zip Pyodide expects. */
async function rebuildArchive(jsonPath) {
  const unpacked = await (await countedFetch(BASE + jsonPath)).json();
  const enc = new TextEncoder();
  const entries = Object.entries(unpacked.text).map(([name, text]) => ({ name, data: enc.encode(text) }));
  for (const [name, file] of Object.entries(unpacked.wasm)) {
    const res = await countedFetch(BASE + file);
    if (!res.ok) throw new Error(`Couldn't load ${file} (${res.status}).`);
    entries.push({ name, data: new Uint8Array(await res.arrayBuffer()) });
  }
  return makeZip(entries);
}

// While booting, every download Pyodide makes goes through here: archives are rebuilt from
// their unpacked parts, everything else is fetched normally (and counted for the progress bar).
window.fetch = async (input, init) => {
  const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
  const name = url.startsWith(BASE) ? url.slice(BASE.length).split('?')[0] : null;
  if (name && manifest.archives?.[name]) {
    try {
      const zip = await rebuildArchive(manifest.archives[name]);
      return new Response(zip, { status: 200, headers: { 'Content-Type': 'application/zip' } });
    } catch (err) {
      abort(new Error(`Couldn't load ${name}: ${err.message}`));
      throw err;
    }
  }
  return countedFetch(input, init);
};

/** Load a script file and wait for it to finish. */
function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = resolve;
    s.onerror = () => reject(new Error("Couldn't load Python for the browser."));
    document.head.append(s);
  });
}

/** Give up with a clear message if a download failed, or nothing has arrived for a while. */
function withWatchdog(promise, what, quietSeconds = 45) {
  let timer;
  const stalled = new Promise((_, reject) => {
    timer = setInterval(() => {
      if (Date.now() - lastProgress > quietSeconds * 1000) {
        reject(new Error(`${what} stopped: nothing arrived for ${quietSeconds} seconds.`));
      }
    }, 1000);
  });
  return Promise.race([promise, aborted, stalled]).finally(() => clearInterval(timer));
}

/**
 * Start the preview: load Python into the page, rebuild and install the libraries, unpack AjaxOS's code, start the app
 * with demo data, then load the normal website talking to it.
 */
async function boot() {
  say('Loading Python for the browser (first visit only)…');
  await loadScript(`${BASE}pyodide.js`);
  const py = await withWatchdog(window.loadPyodide({ indexURL: BASE }), 'Starting Python');

  say('Loading FastAPI, Pydantic and SQLAlchemy…');
  // Rebuilt archives differ byte-for-byte from the originals (same files, no compression), so the
  // checksum check is skipped; the build script verified every original against Pyodide's checksums.
  await withWatchdog(py.loadPackage(['fastapi', 'sqlalchemy', 'pydantic'], { messageCallback: () => {}, checkIntegrity: !manifest.archives || !Object.keys(manifest.archives).length }), 'Loading libraries');

  say('Loading AjaxOS…');
  const app = await (await countedFetch(`app.json?v=${manifest.app_version || ''}`)).json();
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
    await new Promise((ok, no) => py.FS.syncfs(true, (e) => (e ? no(e) : ok())));
    persistent = true;
  } catch (err) { console.warn('Browser storage unavailable; the preview will reset on reload.', err); }

  say('Building the demo projects (first visit takes a few seconds)…');
  await new Promise((r) => setTimeout(r, 30)); // let the message paint before Python gets busy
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
  await refreshWebsiteFiles();
  $('#boot').remove();
  await import('./static/js/app.js');
}

/** After an update, make the browser fetch the website's modules again instead of reusing old
 *  copies, so it never runs a mix of old and new files. Skipped when the version hasn't changed. */
async function refreshWebsiteFiles() {
  const key = 'ajaxos:app-version';
  let seen = null;
  try { seen = localStorage.getItem(key); } catch { /* storage blocked: refresh every time */ }
  if (!manifest.app_version || seen === manifest.app_version) return;
  say('Loading the latest version…');
  await Promise.all((manifest.static_files || []).map((f) => realFetch(f, { cache: 'reload' }).catch(() => null)));
  try { localStorage.setItem(key, manifest.app_version); } catch { /* fine */ }
}

boot().catch((err) => {
  console.error(err);
  window.fetch = realFetch;
  fail(err.message || String(err));
});
