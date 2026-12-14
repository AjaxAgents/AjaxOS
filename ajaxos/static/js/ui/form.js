// ============================================================================
// Forms in a dialog, described as data.
//
// ELI5: instead of hand-writing HTML for every "Create RFI" / "Book delivery"
// form, a page lists its fields and formModal() draws them, collects the answers,
// checks required ones, and calls onSubmit(values). If onSubmit throws (e.g. the
// server said no), the message is shown in the dialog and it stays open.
//
// Field: { name, label, type: text|textarea|number|date|select|time, options: [[value,label]...],
//          required, value, span: 2 (full width), hint, placeholder, list: [...] (suggestions) }
// ============================================================================

import { html, raw } from '../core/dom.js';
import { icon } from './icons.js';
import { openModal } from './overlay.js';

/** Draw one form field from a description: text, number, date, select, textarea or checkbox, with its label and hint. */
export function fieldHtml(f) {
  const id = `f-${f.name}`;
  const common = html`id="${id}" name="${f.name}" ${f.required ? 'required' : ''} ${f.placeholder ? raw(`placeholder="${f.placeholder}"`) : ''}`;
  let control;
  if (f.type === 'textarea') control = html`<textarea class="textarea" ${common} rows="${f.rows || 4}">${f.value ?? ''}</textarea>`;
  else if (f.type === 'select') {
    control = html`<select class="select" ${common}>${(f.options || []).map(([v, l]) => html`<option value="${v}" ${String(v) === String(f.value ?? '') ? 'selected' : ''}>${l}</option>`)}</select>`;
  } else {
    control = html`<input class="input" type="${f.type || 'text'}" ${common} value="${f.value ?? ''}" ${f.min !== undefined ? raw(`min="${f.min}"`) : ''} ${f.max !== undefined ? raw(`max="${f.max}"`) : ''} ${f.step ? raw(`step="${f.step}"`) : ''} ${f.list ? raw(`list="${id}-list"`) : ''}>
      ${f.list ? html`<datalist id="${id}-list">${f.list.map((v) => html`<option value="${v}">`)}</datalist>` : ''}`;
  }
  return html`<div class="field ${f.span === 2 ? 'span-2' : ''}"><label for="${id}">${f.label}${f.required ? html` <span class="t-crit">*</span>` : ''}</label>${control}${f.hint ? html`<span class="hint">${f.hint}</span>` : ''}</div>`;
}

/** Read a form's values; numbers become numbers, empty strings are left out. */
export function readForm(form, fields) {
  const out = {};
  fields.forEach((f) => {
    const v = form.elements[f.name]?.value;
    if (v === undefined || v === '') return;
    out[f.name] = f.type === 'number' || f.numeric ? Number(v) : v;
  });
  return out;
}

/**
 * Open a dialog with a form built from a list of field descriptions; on Save it checks required fields, hands the values
 * to onSubmit and shows any error.
 */
export function formModal({ title, fields, submitLabel = 'Save', onSubmit, intro = '', wide = false, onChange }) {
  const body = document.createElement('form');
  body.noValidate = true;
  body.innerHTML = String(html`${intro ? html`<div style="margin-bottom:14px">${intro}</div>` : ''}<div class="form-grid">${fields.map(fieldHtml)}</div>
    <div class="form-error t-crit small" role="alert" style="margin-top:10px"></div><div data-slot="extra"></div>`);
  const err = body.querySelector('.form-error');
  const submit = async () => {
    const missing = fields.filter((f) => f.required && !body.elements[f.name].value.trim());
    if (missing.length) { err.textContent = `Fill in: ${missing.map((f) => f.label).join(', ')}.`; body.elements[missing[0].name].focus(); return false; }
    try { await onSubmit(readForm(body, fields), body); return true; } catch (e) { err.innerHTML = String(html`${raw(icon('circle-x', 14))} ${e.message}`); return false; }
  };
  body.addEventListener('submit', (e) => { e.preventDefault(); submit().then((ok) => ok && m.close()); });
  if (onChange) body.addEventListener('input', () => onChange(readForm(body, fields), body));
  const m = openModal({ title, body, wide, actions: [{ label: 'Cancel', kind: 'ghost' }, { label: submitLabel, kind: 'primary', onClick: () => submit() }] });
  if (onChange) onChange(readForm(body, fields), body);
  return m;
}
