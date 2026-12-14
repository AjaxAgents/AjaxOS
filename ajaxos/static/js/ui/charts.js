// ============================================================================
// Charts: small, dependency-free SVG charts (line, bar, segmented bar, sparkline).
//
// ELI5: give a chart some labels and numbers and it draws itself to fit its box,
// redraws when the box is resized, and shows exact values when you hover.
//
// House rules (from our data-viz guidelines, see docs/DESIGN.md):
//   - colours mean identity only: var(--series-1..3); "planned/baseline" is grey + dashed
//   - one y-axis per chart; thin 2px lines; rounded bar tops; quiet gridlines
//   - 2+ series always get a legend; text is never drawn in a series colour
// ============================================================================

import { esc } from '../core/dom.js';

const NS = 'http://www.w3.org/2000/svg';

/** Round a chart's top value up to a tidy number (1, 2, 2.5 or 5 times a power of ten) so the gridlines read well. */
function niceMax(v) {
  if (v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v));
  const n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}

/** Re-render `draw()` whenever the host's width changes. */
function responsive(host, draw) {
  host.classList.add('chart');
  let w = 0;
  const ro = new ResizeObserver(() => {
    if (Math.abs(host.clientWidth - w) < 2) return;
    w = host.clientWidth;
    draw(w);
  });
  ro.observe(host);
  draw(host.clientWidth || 600);
  return () => ro.disconnect();
}

/** The colour key under a chart (only when it has two or more series). */
function legend(series) {
  if (series.length < 2) return '';
  return `<div class="chart-legend">${series.map((s) => `<span><i class="${s.dashed ? 'dash' : ''}" style="--c:${s.color}"></i>${esc(s.name)}</span>`).join('')}</div>`;
}

/** The small box that follows the mouse over a chart, showing the values under it. */
function tooltip(host) {
  let tip = host.querySelector('.chart-tip');
  if (!tip) { tip = document.createElement('div'); tip.className = 'chart-tip'; host.append(tip); }
  return {
    show(x, y, content) {
      tip.innerHTML = content;
      tip.style.display = 'block';
      const w = tip.offsetWidth;
      tip.style.left = `${Math.min(Math.max(x - w / 2, 0), host.clientWidth - w)}px`;
      tip.style.top = `${Math.max(y - tip.offsetHeight - 10, 0)}px`;
    },
    hide() { tip.style.display = 'none'; },
  };
}

/**
 * Line chart with a hover crosshair.
 * opts: { labels: [..], series: [{ name, color, values, dashed }], format: v => string, height }
 */
export function lineChart(host, { labels, series, format = String, height = 220 }) {
  return responsive(host, (width) => {
    const pad = { l: 56, r: 14, t: 12, b: 26 };
    const W = Math.max(width, 240), H = height;
    const max = niceMax(Math.max(1, ...series.flatMap((s) => s.values.filter((v) => v !== null))));
    const x = (i) => pad.l + (labels.length <= 1 ? 0 : (i * (W - pad.l - pad.r)) / (labels.length - 1));
    const y = (v) => pad.t + (1 - v / max) * (H - pad.t - pad.b);
    const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * max);
    const every = Math.ceil(labels.length / Math.max(2, Math.floor((W - pad.l) / 64)));
    const path = (vals) => vals.map((v, i) => (v === null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(' L');
    host.innerHTML = `${legend(series)}<svg xmlns="${NS}" width="${W}" height="${H}" role="img" aria-label="${esc(series.map((s) => s.name).join(', '))}">
      ${ticks.map((t) => `<line class="grid" x1="${pad.l}" x2="${W - pad.r}" y1="${y(t)}" y2="${y(t)}"/><text class="axis" x="${pad.l - 8}" y="${y(t) + 4}" text-anchor="end">${esc(format(t))}</text>`).join('')}
      ${labels.map((l, i) => (i % every === 0 || i === labels.length - 1 ? `<text class="axis" x="${x(i)}" y="${H - 6}" text-anchor="middle">${esc(l)}</text>` : '')).join('')}
      ${series.map((s) => `<path d="M${path(s.values)}" fill="none" stroke="${s.color}" stroke-width="2" ${s.dashed ? 'stroke-dasharray="5 4"' : ''} stroke-linejoin="round" stroke-linecap="round"/>`).join('')}
      <line class="xhair" y1="${pad.t}" y2="${H - pad.b}" x1="-10" x2="-10"/>
      ${series.map((s, k) => `<circle class="hdot" data-k="${k}" r="4" cx="-10" cy="-10" fill="${s.color}"/>`).join('')}
      <rect x="${pad.l}" y="0" width="${W - pad.l - pad.r}" height="${H}" fill="transparent" class="hit"/>
    </svg>`;
    const svg = host.querySelector('svg');
    const tip = tooltip(host);
    svg.querySelector('.hit').addEventListener('pointermove', (e) => {
      const r = svg.getBoundingClientRect();
      const i = Math.round(((e.clientX - r.left - pad.l) / (W - pad.l - pad.r)) * (labels.length - 1));
      if (i < 0 || i >= labels.length) return;
      svg.querySelector('.xhair').setAttribute('x1', x(i));
      svg.querySelector('.xhair').setAttribute('x2', x(i));
      svg.querySelectorAll('.hdot').forEach((c) => {
        const v = series[c.dataset.k].values[i];
        c.setAttribute('cx', v === null ? -10 : x(i));
        c.setAttribute('cy', v === null ? -10 : y(v));
      });
      tip.show(x(i), y(Math.max(...series.map((s) => s.values[i] ?? 0))) + (host.querySelector('.chart-legend')?.offsetHeight || 0),
        `<b>${esc(labels[i])}</b>${series.map((s) => `<div><i style="--c:${s.color}"></i>${esc(s.name)}<span>${esc(s.values[i] === null ? '—' : format(s.values[i]))}</span></div>`).join('')}`);
    });
    svg.querySelector('.hit').addEventListener('pointerleave', () => { tip.hide(); svg.querySelector('.xhair').setAttribute('x1', -10); svg.querySelector('.xhair').setAttribute('x2', -10); svg.querySelectorAll('.hdot').forEach((c) => c.setAttribute('cx', -10)); });
  });
}

/**
 * Vertical bar chart (one or two series side by side).
 * opts: { labels, series: [{ name, color, values }], format, height, highlight: index }
 */
export function barChart(host, { labels, series, format = String, height = 200, highlight = -1 }) {
  return responsive(host, (width) => {
    const pad = { l: 44, r: 8, t: 10, b: 24 };
    const W = Math.max(width, 200), H = height;
    const max = niceMax(Math.max(1, ...series.flatMap((s) => s.values)));
    const slot = (W - pad.l - pad.r) / labels.length;
    const gap = 2;
    const bw = Math.max(2, Math.min(28, (slot * 0.72 - gap * (series.length - 1)) / series.length));
    const y = (v) => pad.t + (1 - v / max) * (H - pad.t - pad.b);
    const base = y(0);
    const every = Math.ceil(labels.length / Math.max(2, Math.floor((W - pad.l) / 46)));
    const bars = [];
    labels.forEach((_, i) => {
      const groupW = bw * series.length + gap * (series.length - 1);
      series.forEach((s, k) => {
        const v = s.values[i] || 0;
        const bx = pad.l + i * slot + (slot - groupW) / 2 + k * (bw + gap);
        const top = y(v), h = Math.max(0, base - top), rr = Math.min(3, bw / 2, h);
        // Rounded top, square bottom (anchored to the baseline).
        bars.push(`<path class="bar-mark ${highlight >= 0 && i !== highlight ? 'dim' : ''}" fill="${s.color}" d="M${bx},${base} V${top + rr} Q${bx},${top} ${bx + rr},${top} H${bx + bw - rr} Q${bx + bw},${top} ${bx + bw},${top + rr} V${base} Z"/>`);
      });
      bars.push(`<rect class="hit" data-i="${i}" x="${pad.l + i * slot}" y="${pad.t}" width="${slot}" height="${H - pad.t - pad.b}" fill="transparent"/>`);
    });
    host.innerHTML = `${legend(series)}<svg xmlns="${NS}" width="${W}" height="${H}" role="img">
      ${[0, 0.5, 1].map((f) => `<line class="grid" x1="${pad.l}" x2="${W - pad.r}" y1="${y(f * max)}" y2="${y(f * max)}"/><text class="axis" x="${pad.l - 6}" y="${y(f * max) + 4}" text-anchor="end">${esc(format(f * max))}</text>`).join('')}
      ${bars.join('')}
      ${labels.map((l, i) => (i % every === 0 ? `<text class="axis" x="${pad.l + i * slot + slot / 2}" y="${H - 6}" text-anchor="middle">${esc(l)}</text>` : '')).join('')}
    </svg>`;
    const tip = tooltip(host);
    host.querySelectorAll('.hit').forEach((r) => {
      r.addEventListener('pointerenter', () => {
        const i = Number(r.dataset.i);
        const top = Math.min(...series.map((s) => y(s.values[i] || 0)));
        tip.show(pad.l + i * slot + slot / 2, top + (host.querySelector('.chart-legend')?.offsetHeight || 0),
          `<b>${esc(labels[i])}</b>${series.map((s) => `<div><i style="--c:${s.color}"></i>${esc(s.name)}<span>${esc(format(s.values[i] || 0))}</span></div>`).join('')}`);
      });
      r.addEventListener('pointerleave', () => tip.hide());
    });
  });
}

/** One horizontal bar split into parts (e.g. submittals by status), with a legend + counts. */
export function segmentBar(segments, { format = String } = {}) {
  const total = segments.reduce((a, s) => a + s.value, 0) || 1;
  return `<div class="segbar" role="img">${segments.filter((s) => s.value).map((s) =>
    `<span style="flex:${s.value};--c:${s.color}" title="${esc(s.label)}: ${esc(format(s.value))}"></span>`).join('')}</div>
    <div class="seg-legend">${segments.map((s) => `<span><i style="--c:${s.color}"></i>${esc(s.label)} <b>${esc(format(s.value))}</b> <em>${Math.round((s.value / total) * 100)}%</em></span>`).join('')}</div>`;
}

/** A tiny trend line for KPI tiles. Returns an SVG string. */
export function sparkline(values, { width = 96, height = 26, color = 'var(--series-1)' } = {}) {
  if (!values.length) return '';
  const max = Math.max(...values), min = Math.min(...values);
  const pts = values.map((v, i) => `${((i / Math.max(values.length - 1, 1)) * (width - 4) + 2).toFixed(1)},${(height - 3 - ((v - min) / (max - min || 1)) * (height - 6)).toFixed(1)}`);
  return `<svg width="${width}" height="${height}" aria-hidden="true"><polyline points="${pts.join(' ')}" fill="none" stroke="${color}" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
}
