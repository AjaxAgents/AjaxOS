// ============================================================================
// The page shown when someone opens (by link) a tool that isn't built yet.
// From menus they get the hazard-tape popup instead; this is the same idea as a
// full page, so a shared link to a future tool still explains itself.
// ============================================================================

import { html, mount, raw } from '../core/dom.js';
import { pageHead } from '../shell/page.js';
import { sourceLabel } from '../shell/shell.js';
import { icon } from '../ui/icons.js';

/** The page for a tool that isn't built yet: what it will do, where its data will come from, and the hazard tape. */
export function render(ctx) {
  const t = ctx.tool;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, {})}
    <div class="panel uc-page">
      <div class="tape tape-top"><span>UNDER CONSTRUCTION</span></div>
      <div class="uc-cone" style="width:64px;height:64px;border-radius:50%;display:grid;place-items:center;background:var(--warn-soft);color:#D98A00;margin-top:30px">${raw(icon('construction', 32))}</div>
      <h2 style="font-size:28px">${t.name} is under construction</h2>
      <p class="muted" style="max-width:520px">${t.blurb} Not yet implemented.</p>
      <span class="pill plain">${raw(icon('plug', 13))}Data source: ${sourceLabel(t.source)}</span>
      <a class="btn btn-primary" style="margin-top:8px" href="${ctx.project ? `#/p/${ctx.project.id}/home` : '#/portfolio'}">Back to ${ctx.project ? 'project home' : 'portfolio'}</a>
    </div></div>`);
}
