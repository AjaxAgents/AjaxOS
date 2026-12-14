// ============================================================================
// DataTable: the sortable, searchable, filterable, customizable table used by
// every register (submittals, RFIs, budget, deliveries...).
//
// ELI5: you hand it a list of rows and a description of the columns. It draws a
// table with a search box, "Filters", "Group by" and "Columns" buttons. People
// can click headers to sort, hide or drag columns into their own order, and
// group rows - and those choices are remembered per person (saved under
// "table:<id>" in their preferences).
//
// Column description:
//   { key: 'status', label: 'Status',
//     value: (row) => row.status,          // what to sort/search/filter on (default row[key])
//     render: (row) => html`...`,          // how to draw the cell (default: the value)
//     num: true,                           // right-align numbers
//     hidden: true,                        // hidden until the user turns it on
//     filter: true,                        // offer it under "Filters"
//     group: true }                        // offer it under "Group by"
// ============================================================================

import { $, debounce, el, esc, html, raw } from '../core/dom.js';
import { getPref, setPref } from '../core/store.js';
import { sortable } from './dnd.js';
import { icon } from './icons.js';
import { popover } from './overlay.js';

/**
 * The table every register uses: search, filters, group-by, sortable headers, a column chooser with drag-to-reorder, and
 * your choices remembered per person.
 */
export class DataTable {
  /** Set up the table from its options, restoring this person's saved column order, hidden columns, sort and grouping. */
  constructor(host, opts) {
    this.host = host;
    this.o = { rowKey: 'id', search: true, emptyText: 'Nothing here yet.', ...opts };
    this.allCols = opts.columns;
    this.rows = opts.rows || [];
    this.query = '';
    this.filters = {}; // key -> Set of allowed values
    const saved = getPref(`table:${opts.id}`, {});
    this.order = saved.order?.filter((k) => this.allCols.some((c) => c.key === k)) || [];
    this.allCols.forEach((c) => !this.order.includes(c.key) && this.order.push(c.key));
    this.hidden = new Set(saved.hidden || this.allCols.filter((c) => c.hidden).map((c) => c.key));
    this.sort = saved.sort || opts.sort || null;
    this.group = saved.group ?? opts.group ?? '';
    this.selected = null;
    this.build();
  }

  // --- saved per-person choices -------------------------------------------------------
  save() {
    setPref(`table:${this.o.id}`, { order: this.order, hidden: [...this.hidden], sort: this.sort, group: this.group });
  }

  /** The column description with this key. */
  col(key) { return this.allCols.find((c) => c.key === key); }
  /** The columns to draw, in this person's order, minus the hidden ones. */
  visibleCols() { return this.order.map((k) => this.col(k)).filter((c) => c && !this.hidden.has(c.key)); }
  /** A cell's value for sorting, searching and filtering (the column's value() if it has one). */
  val(c, r) { return c.value ? c.value(r) : r[c.key]; }

  /** Swap in new rows and redraw the body. */
  setRows(rows) { this.rows = rows; this.renderBody(); }
  /** Highlight one row (e.g. the one whose drawer is open). */
  select(id) { this.selected = id; this.host.querySelectorAll('tbody tr').forEach((tr) => tr.classList.toggle('sel', tr.dataset.key === String(id))); }

  // --- the frame: toolbar + table + footer ---------------------------------------------
  build() {
    const groupable = this.allCols.filter((c) => c.group);
    this.host.innerHTML = '';
    this.root = el(html`<div class="dt-wrap">
      <div class="dt-toolbar">
        ${this.o.search ? html`<div class="search-box">${raw(icon('search', 15))}<input class="input" type="search" placeholder="${this.o.searchPlaceholder || 'Search'}" aria-label="Search table"></div>` : ''}
        ${this.allCols.some((c) => c.filter) ? html`<button class="btn" data-act="filters">${raw(icon('filter', 15))}Filters</button>` : ''}
        ${groupable.length ? html`<select class="select" data-act="group" style="width:auto" aria-label="Group by">
            <option value="">No grouping</option>
            ${groupable.map((c) => html`<option value="${c.key}" ${this.group === c.key ? 'selected' : ''}>Group by ${c.label.toLowerCase()}</option>`)}
          </select>` : ''}
        <div class="dt-chips"></div>
        <div class="right row">${this.o.toolbarRight || ''}
          <button class="btn btn-icon" data-act="columns" data-tip="Columns" aria-label="Choose columns">${raw(icon('columns-3', 16))}</button></div>
      </div>
      <div class="dt-scroll"><table class="dt"><thead></thead><tbody></tbody><tfoot></tfoot></table></div>
      <div class="dt-foot"><span class="dt-count"></span><span class="right">${this.o.footNote || ''}</span></div>
    </div>`);
    this.host.append(this.root);

    const search = $('input[type=search]', this.root);
    search?.addEventListener('input', debounce(() => { this.query = search.value.trim().toLowerCase(); this.renderBody(); }, 120));
    $('[data-act=group]', this.root)?.addEventListener('change', (e) => { this.group = e.target.value; this.save(); this.renderBody(); });
    $('[data-act=filters]', this.root)?.addEventListener('click', (e) => this.filterMenu(e.currentTarget));
    $('[data-act=columns]', this.root).addEventListener('click', (e) => this.columnMenu(e.currentTarget));
    $('thead', this.root).addEventListener('click', (e) => {
      const th = e.target.closest('th[data-key]');
      if (!th) return;
      const key = th.dataset.key;
      this.sort = !this.sort || this.sort.key !== key ? { key, dir: 'asc' } : this.sort.dir === 'asc' ? { key, dir: 'desc' } : null;
      this.save();
      this.render();
    });
    $('tbody', this.root).addEventListener('click', (e) => {
      const tr = e.target.closest('tr[data-key]');
      if (!tr || e.target.closest('a, button, input, select')) return;
      const row = this.rows.find((r) => String(r[this.o.rowKey]) === tr.dataset.key);
      if (row) { this.select(tr.dataset.key); this.o.onRowClick?.(row); }
    });
    this.render();
  }

  /** Redraw the header and the rows. */
  render() { this.renderHead(); this.renderBody(); }

  /** Draw the header row, with an arrow on the sorted column. */
  renderHead() {
    const cols = this.visibleCols();
    $('thead', this.root).innerHTML = String(html`<tr>${cols.map((c) => {
      const s = this.sort?.key === c.key ? raw(icon(this.sort.dir === 'asc' ? 'arrow-up' : 'arrow-down', 13)) : '';
      return html`<th data-key="${c.key}" class="sortable ${c.num ? 'num' : ''}" style="${c.width ? `width:${c.width}` : ''}"
        aria-sort="${this.sort?.key === c.key ? (this.sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}">${c.label}<span class="sort">${s}</span></th>`;
    })}</tr>`);
  }

  /** Rows after search + filters + sort. */
  visibleRows() {
    let rows = this.rows;
    if (this.query) {
      rows = rows.filter((r) => this.allCols.some((c) => String(this.val(c, r) ?? '').toLowerCase().includes(this.query)));
    }
    for (const [key, allowed] of Object.entries(this.filters)) {
      if (!allowed.size) continue;
      const c = this.col(key);
      rows = rows.filter((r) => allowed.has(String(this.val(c, r) ?? '')));
    }
    if (this.sort) {
      const c = this.col(this.sort.key);
      const dir = this.sort.dir === 'asc' ? 1 : -1;
      rows = [...rows].sort((a, b) => {
        const x = this.val(c, a), y = this.val(c, b);
        if (x === y) return 0;
        if (x === null || x === undefined || x === '') return 1;
        if (y === null || y === undefined || y === '') return -1;
        return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true })) * dir;
      });
    }
    return rows;
  }

  /**
   * Draw the rows that pass the search and filters, sorted, optionally grouped, plus the totals row and the 'n of m items'
   * count.
   */
  renderBody() {
    const cols = this.visibleCols();
    const rows = this.visibleRows();
    const cell = (c, r) => html`<td class="${c.num ? 'num' : ''} ${c.cls || ''}">${c.render ? c.render(r) : (this.val(c, r) ?? '')}</td>`;
    const tr = (r) => html`<tr data-key="${r[this.o.rowKey]}" class="${String(r[this.o.rowKey]) === String(this.selected) ? 'sel' : ''}">${cols.map((c) => cell(c, r))}</tr>`;
    let body;
    if (!rows.length) {
      body = html`<tr><td colspan="${cols.length}" style="height:auto;cursor:default"><div class="empty">${raw(icon('search', 26))}<div>${this.query || Object.values(this.filters).some((s) => s.size) ? 'No rows match your search or filters.' : this.o.emptyText}</div></div></td></tr>`;
    } else if (this.group && this.col(this.group)) {
      const gc = this.col(this.group);
      const groups = new Map();
      rows.forEach((r) => { const k = String(this.val(gc, r) ?? '—'); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(r); });
      body = [...groups.entries()].map(([k, rs]) => html`<tr class="group"><td colspan="${cols.length}">${k || '—'} <span class="muted">(${rs.length})</span></td></tr>${rs.map(tr)}`);
    } else {
      body = rows.map(tr);
    }
    $('tbody', this.root).innerHTML = String(html`${body}`);
    const foot = this.o.footer ? this.o.footer(rows) : null;
    $('tfoot', this.root).innerHTML = foot ? String(html`<tr>${cols.map((c) => html`<td class="${c.num ? 'num' : ''}">${foot[c.key] ?? ''}</td>`)}</tr>`) : '';
    $('.dt-count', this.root).textContent = rows.length === this.rows.length ? `${rows.length} items` : `${rows.length} of ${this.rows.length} items`;
    this.renderChips();
  }

  /** Show each active filter as a chip with an x to remove it. */
  renderChips() {
    const host = $('.dt-chips', this.root);
    host.innerHTML = '';
    for (const [key, allowed] of Object.entries(this.filters)) {
      if (!allowed.size) continue;
      const chip = el(`<span class="chip">${esc(this.col(key).label)}: ${esc([...allowed].join(', '))}<button aria-label="Remove filter">${icon('x', 12)}</button></span>`);
      chip.querySelector('button').addEventListener('click', () => { delete this.filters[key]; this.renderBody(); });
      host.append(chip);
    }
  }

  /** The Filters pop-up: a tick list of values for each filterable column. */
  filterMenu(anchor) {
    popover(anchor, (node) => {
      node.style.width = '300px';
      node.style.padding = '10px';
      this.allCols.filter((c) => c.filter).forEach((c) => {
        const values = [...new Set(this.rows.map((r) => String(this.val(c, r) ?? '')).filter(Boolean))].sort();
        const sel = this.filters[c.key] || new Set();
        const box = el(html`<div style="margin-bottom:10px"><div class="label" style="margin-bottom:4px">${c.label}</div>
          <div class="col" style="gap:2px;max-height:180px;overflow:auto">${values.map((v) => html`
            <label class="row small" style="gap:8px;padding:3px 2px;cursor:pointer"><input type="checkbox" value="${v}" ${sel.has(v) ? 'checked' : ''}>${v}</label>`)}</div></div>`);
        box.addEventListener('change', (e) => {
          const set = this.filters[c.key] || (this.filters[c.key] = new Set());
          e.target.checked ? set.add(e.target.value) : set.delete(e.target.value);
          this.renderBody();
        });
        node.append(box);
      });
      const clear = el('<button class="btn btn-sm">Clear all filters</button>');
      clear.addEventListener('click', () => { this.filters = {}; this.renderBody(); node.querySelectorAll('input').forEach((i) => (i.checked = false)); });
      node.append(clear);
    });
  }

  /** The Columns pop-up: tick columns on or off and drag them into your own order (saved for you). */
  columnMenu(anchor) {
    popover(anchor, (node) => {
      node.classList.add('colmenu');
      node.style.padding = '8px';
      node.append(el('<div class="small muted" style="padding:2px 8px 6px">Show, hide and drag to reorder</div>'));
      const list = el('<div class="col" style="gap:1px"></div>');
      this.order.forEach((k) => {
        const c = this.col(k);
        list.append(el(html`<div class="colmenu-item" data-id="${k}">${raw(icon('grip-vertical', 14))}
          <label class="row grow" style="gap:8px;cursor:pointer" data-nodrag><input type="checkbox" ${this.hidden.has(k) ? '' : 'checked'}>${c.label}</label></div>`));
      });
      list.addEventListener('change', (e) => {
        const k = e.target.closest('[data-id]').dataset.id;
        e.target.checked ? this.hidden.delete(k) : this.hidden.add(k);
        this.save();
        this.render();
      });
      sortable(list, { items: '.colmenu-item', onEnd: (ids) => { this.order = ids; this.save(); this.render(); } });
      node.append(list);
      const reset = el('<button class="btn btn-sm" style="margin:8px 4px 2px">Reset columns</button>');
      reset.addEventListener('click', () => {
        this.order = this.allCols.map((c) => c.key);
        this.hidden = new Set(this.allCols.filter((c) => c.hidden).map((c) => c.key));
        this.save(); this.render(); node.remove();
      });
      node.append(reset);
    }, { align: 'right' });
  }
}
