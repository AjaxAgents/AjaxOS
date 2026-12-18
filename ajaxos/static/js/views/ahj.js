// ============================================================================
// AHJ Portals: every building department Ajax works with, and the link to its
// online inspection portal.
//
// ELI5: each city or county has its own website for requesting inspections.
// Instead of everyone keeping bookmarks, the links live here (and on each
// project's Inspections page). People with inspection rights can add a
// building department or fix a link.
// ============================================================================

import { api } from '../core/api.js';
import { html, mount, raw } from '../core/dom.js';
import { can } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { formModal } from '../ui/form.js';
import { icon } from '../ui/icons.js';
import { toast } from '../ui/overlay.js';

/**
 * The AHJ Portals page: every building department with its inspection-scheduling portal link, editable by people who can
 * manage inspections.
 */
export async function render(ctx) {
  let rows = await api.get('/api/ahj');
  if (!ctx.isCurrent()) return;
  const write = can('inspections', 'write');
  const fields = (a = {}) => [
    { name: 'name', label: 'Name', value: a.name || '', required: true, span: 2, placeholder: 'City of Tampa Construction Services' },
    { name: 'jurisdiction', label: 'Jurisdiction', value: a.jurisdiction || '', placeholder: 'City of Tampa, FL' },
    { name: 'phone', label: 'Phone', value: a.phone || '' },
    { name: 'portal_url', label: 'Inspection portal link', value: a.portal_url || '', span: 2, hint: 'Must start with https://' },
  ];
  const draw = () => mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, { title: 'AHJ Portals', crumbs: [['Ajax Building Company', '#/portfolio']], sub: 'Building departments and where to request inspections.',
      actions: write ? html`<button class="btn" data-add>${raw(icon('plus', 16))}Add jurisdiction</button>` : '' })}
    ${rows.length ? '' : html`<div class="panel"><div class="empty">${raw(icon('landmark', 28))}<b>No building departments yet</b>
      <div>${write ? 'Add the first one: its name and the link to its inspection portal.' : 'People who manage inspections can add them here.'}</div></div></div>`}
    <div class="ahj-grid">${rows.map((a) => html`<section class="panel ahj-card">
      <div class="row" style="align-items:flex-start"><span class="ahj-ic">${raw(icon('landmark', 20))}</span><div class="grow"><h3>${a.name}</h3><div class="muted small">${a.jurisdiction}</div></div>
        ${write ? html`<button class="btn btn-ghost btn-icon btn-sm" data-edit="${a.id}" aria-label="Edit ${a.name}">${raw(icon('pencil', 15))}</button>` : ''}</div>
      ${a.phone ? html`<div class="row small">${raw(icon('phone', 14))}${a.phone}</div>` : ''}
      <div class="small muted ellipsis" title="${a.portal_url}">${a.portal_url}</div>
      ${a.portal_url ? html`<a class="btn btn-primary" href="${a.portal_url}" target="_blank" rel="noopener">${raw(icon('external-link', 16))}Open portal</a>` : ''}
    </section>`)}</div></div>`);
  const onEdit = (e) => {
    if (e.target.closest('[data-add]')) {
      formModal({
        title: 'Add a jurisdiction', submitLabel: 'Add', fields: fields(),
        onSubmit: async (v) => { await api.post('/api/ahj', v); rows = await api.get('/api/ahj'); redraw(); toast('Added', 'ok'); },
      });
      return;
    }
    const b = e.target.closest('[data-edit]');
    if (!b) return;
    const a = rows.find((x) => x.id === Number(b.dataset.edit));
    formModal({
      title: `Edit ${a.name}`, fields: fields(a),
      onSubmit: async (v) => { await api.patch(`/api/ahj/${a.id}`, v); rows = await api.get('/api/ahj'); redraw(); toast('Saved', 'ok'); },
    });
  };
  // Listen on the page element (re-created on each draw), never on #main, which outlives this page.
  const redraw = () => { draw(); ctx.main.querySelector('.page').addEventListener('click', onEdit); };
  redraw();
}
