// ============================================================================
// Overlays: modals, the Under Construction popup, side drawers, toasts and
// dropdown popovers. Everything that floats above the page lives here.
//
// ELI5:
//   openModal({...})        a centred dialog box (forms, confirmations)
//   underConstruction(name) the hazard-tape "not built yet" box
//   openDrawer({...})       a panel that slides in from the right to show details
//   toast('Saved')          a little message at the bottom that fades away
//   popover(button, fn)     a dropdown menu anchored under a button
// ============================================================================

import { el, esc, html, raw } from '../core/dom.js';
import { icon } from './icons.js';

// ---------------------------------------------------------------------------- modal

let modalStack = [];

/**
 * Open a dialog. `body` may be safe HTML or an element.
 * `actions`: [{ label, kind: 'primary'|'ghost'|'danger', onClick(close) }]. Return false from onClick to keep it open.
 * Returns { root, close }.
 */
export function openModal({ title = '', body = '', actions = [], wide = false, className = '', onClose } = {}) {
  const lastFocus = document.activeElement;
  const overlay = el(html`<div class="overlay" role="presentation">
    <div class="modal ${wide ? 'wide' : ''} ${className}" role="dialog" aria-modal="true" aria-label="${title}">
      ${title ? html`<div class="modal-head"><h2>${title}</h2>
        <button class="btn btn-ghost btn-icon right" data-close aria-label="Close">${raw(icon('x'))}</button></div>` : ''}
      <div class="modal-body"></div>
      ${actions.length ? html`<div class="modal-foot"></div>` : ''}
    </div></div>`);
  const bodyEl = overlay.querySelector('.modal-body');
  if (body instanceof Node) bodyEl.append(body); else bodyEl.innerHTML = String(body);
  const foot = overlay.querySelector('.modal-foot');
  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    overlay.classList.add('closing');
    modalStack = modalStack.filter((m) => m !== close);
    setTimeout(() => { overlay.remove(); lastFocus?.focus?.(); onClose?.(); }, 110);
  };
  actions.forEach((a) => {
    const b = el(html`<button class="btn ${a.kind ? `btn-${a.kind}` : ''}">${a.icon ? raw(icon(a.icon, 16)) : ''}${a.label}</button>`);
    b.addEventListener('click', async () => {
      if (!a.onClick) return close();
      b.disabled = true;
      try { if ((await a.onClick(close, overlay)) !== false) close(); } finally { b.disabled = false; }
    });
    foot.append(b);
  });
  overlay.addEventListener('mousedown', (e) => { if (e.target === overlay) close(); });
  overlay.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', close));
  document.body.append(overlay);
  modalStack.push(close);
  setTimeout(() => (overlay.querySelector('[autofocus], input, select, textarea, .modal-foot .btn-primary') || overlay.querySelector('.modal')).focus?.(), 30);
  return { root: overlay, close };
}

/** The hazard-tape popup for anything not built yet. */
export function underConstruction(what = 'This feature', { note, source } = {}) {
  const srcLabel = { procore: 'Procore', p6: 'Primavera P6', outbuild: 'Outbuild', cmic: 'CMiC', ajaxos: 'AjaxOS' }[source];
  return openModal({
    className: 'uc',
    body: html`
      <div class="tape tape-top"><span>UNDER CONSTRUCTION</span></div>
      <div class="tape tape-corner"></div>
      <div class="uc-cone">${raw(icon('construction', 28))}</div>
      <h2>Under construction</h2>
      <p class="uc-what">${what}</p>
      <p class="uc-note">${note || 'Not yet implemented. This part of AjaxOS is on the build list.'}</p>
      ${srcLabel ? html`<span class="uc-src">${raw(icon('plug', 14))}Data source: ${srcLabel}</span>` : ''}
      <button class="btn btn-primary" data-close style="margin-top:10px;min-width:120px">Got it</button>`,
  });
}

/** Ask a yes/no question. Resolves true/false. */
export function confirmDialog({ title, message, confirm = 'Confirm', danger = false }) {
  return new Promise((resolve) => {
    let answered = false;
    openModal({
      title, body: html`<p>${message}</p>`,
      actions: [
        { label: 'Cancel', kind: 'ghost' },
        { label: confirm, kind: danger ? 'danger' : 'primary', onClick: () => { answered = true; resolve(true); } },
      ],
      onClose: () => !answered && resolve(false),
    });
  });
}

document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  if (closePopover()) return;
  if (modalStack.length) { modalStack[modalStack.length - 1](); return; }
  if (drawerClose) drawerClose();
});

// ---------------------------------------------------------------------------- drawer

let drawerClose = null;

/** Slide a details panel in from the right. Returns { root, body, close, setBody }. */
export function openDrawer({ title, sub = '', body = '', actions = '', wide = false, onClose } = {}) {
  drawerClose?.(true);
  const wrap = el(html`<div class="drawer-wrap">
    <div class="drawer-scrim"></div>
    <aside class="drawer ${wide ? 'wide' : ''}" role="dialog" aria-label="${title}">
      <div class="drawer-head"><div class="grow"><h2>${title}</h2>${sub ? html`<div class="sub">${sub}</div>` : ''}</div>
        <button class="btn btn-ghost btn-icon" data-close aria-label="Close">${raw(icon('x'))}</button></div>
      <div class="drawer-body"></div>
      ${actions ? html`<div class="drawer-foot">${actions}</div>` : ''}
    </aside></div>`);
  const bodyEl = wrap.querySelector('.drawer-body');
  const setBody = (b) => { if (b instanceof Node) bodyEl.replaceChildren(b); else bodyEl.innerHTML = String(b); };
  setBody(body);
  const close = (instant) => {
    if (drawerClose !== close) return;
    drawerClose = null;
    if (instant) { wrap.remove(); return; }
    wrap.classList.add('closing');
    setTimeout(() => wrap.remove(), 120);
    onClose?.();
  };
  wrap.querySelector('.drawer-scrim').addEventListener('click', () => close());
  wrap.querySelector('[data-close]').addEventListener('click', () => close());
  document.body.append(wrap);
  drawerClose = close;
  return { root: wrap, body: bodyEl, close, setBody };
}
/** Close the side drawer if one is open. */
export const closeDrawer = () => drawerClose?.();

// ---------------------------------------------------------------------------- printing

/** Open the print dialog - or explain why not, where the page is embedded somewhere that blocks it. */
export function printPage() {
  if (window.AjaxOSPreview) {
    toast("Printing isn't available in the browser preview. On the AjaxOS server this opens the print / PDF dialog.", 'warn', 5000);
    return;
  }
  window.print();
}

/** Hand the person a file the page made (a CSV export or template, or bytes such as an .xlsx) as a download. */
export function downloadFile(name, content, mime = 'text/csv') {
  const type = typeof content === 'string' ? `${mime};charset=utf-8` : mime;
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** base64 text -> bytes (files the server sends inside JSON). */
export function fromBase64(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

/** A File -> base64 text, for sending an upload inside JSON (works in the preview too). */
export async function fileToBase64(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/** Rows -> CSV text (every cell quoted, Excel-friendly byte-order mark first). */
export function toCsv(rows) {
  const q = (v) => `"${String(v ?? '').replaceAll('"', '""')}"`;
  return `\ufeff${rows.map((r) => r.map(q).join(',')).join('\r\n')}`;
}

// ---------------------------------------------------------------------------- toast

let toastHost = null;
/** A short message that pops up at the bottom and fades away ('Saved', or an error in red). */
export function toast(message, kind = 'info', ms = 3200) {
  toastHost ||= document.body.appendChild(el('<div class="toasts" role="status" aria-live="polite"></div>'));
  const ic = { ok: 'circle-check', warn: 'triangle-alert', crit: 'circle-x', info: 'info' }[kind] || 'info';
  const t = el(`<div class="toast ${kind}">${icon(ic, 18)}<span>${esc(message)}</span></div>`);
  toastHost.append(t);
  setTimeout(() => { t.classList.add('leaving'); setTimeout(() => t.remove(), 220); }, ms);
}

// ---------------------------------------------------------------------------- popover

let openPop = null;

/** Close whichever popover is open. Returns true if one was. */
export function closePopover() {
  if (!openPop) return false;
  const p = openPop;
  openPop = null;
  p.anchor?.setAttribute('aria-expanded', 'false');
  p.node.remove();
  p.cleanup();
  return true;
}

/**
 * Show a dropdown under `anchor`. `content` is safe HTML / an element, or a function(popEl, close) that fills it.
 * Clicking the same anchor again closes it.
 */
export function popover(anchor, content, { align = 'left', className = '', offset = 6 } = {}) {
  if (openPop && openPop.anchor === anchor) { closePopover(); return null; }
  closePopover();
  const node = el(`<div class="pop ${className}" role="menu"></div>`);
  document.body.append(node);
  const close = () => openPop?.node === node && closePopover();
  if (typeof content === 'function') content(node, close);
  else if (content instanceof Node) node.append(content);
  else node.innerHTML = String(content);
  const place = () => {
    const r = anchor.getBoundingClientRect();
    const w = node.offsetWidth, h = node.offsetHeight;
    let left = align === 'right' ? r.right - w : r.left;
    left = Math.max(8, Math.min(left, window.innerWidth - w - 8));
    let top = r.bottom + offset;
    if (top + h > window.innerHeight - 8 && r.top - h - offset > 8) top = r.top - h - offset;
    node.style.left = `${left}px`;
    node.style.top = `${top}px`;
  };
  place();
  const outside = (e) => { if (!node.contains(e.target) && !anchor.contains(e.target)) closePopover(); };
  setTimeout(() => document.addEventListener('mousedown', outside), 0);
  window.addEventListener('resize', place);
  anchor.setAttribute('aria-expanded', 'true');
  openPop = { node, anchor, cleanup: () => { document.removeEventListener('mousedown', outside); window.removeEventListener('resize', place); } };
  return { node, close, place };
}

/** Convenience: a simple menu of items [{label, icon, onClick, kbd, sep}] */
export function menu(anchor, items, opts) {
  return popover(anchor, (node, close) => {
    node.classList.add('menu');
    items.forEach((it) => {
      if (it.sep) { node.append(el('<div class="menu-sep"></div>')); return; }
      if (it.head) { node.append(el(`<div class="menu-head">${it.head}</div>`)); return; }
      const b = el(`<button class="menu-item" role="menuitem">${it.icon ? icon(it.icon, 16) : ''}<span>${esc(it.label)}</span>${it.kbd ? `<span class="kbd">${esc(it.kbd)}</span>` : ''}</button>`);
      b.addEventListener('click', () => { close(); it.onClick?.(); });
      node.append(b);
    });
  }, opts);
}
