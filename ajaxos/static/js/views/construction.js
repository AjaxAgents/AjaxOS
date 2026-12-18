// ============================================================================
// The page shown when someone opens (by link) a tool that isn't turned on: either
// it isn't built yet, or (on a live site) the system it needs isn't connected yet,
// e.g. "starts working when Procore is connected". From menus they get the
// hazard-tape popup instead; this is the same idea as a full page, so a shared link
// to a future tool still explains itself.
// ============================================================================

import { html, mount, raw } from '../core/dom.js';
import { can, tool } from '../core/store.js';
import { pageHead } from '../shell/page.js';
import { sourceLabel, waitingNote } from '../shell/shell.js';
import { icon } from '../ui/icons.js';

/** The page for a tool that isn't turned on: what it will do, what it's waiting for, and the hazard tape. */
export function render(ctx) {
  const t = ctx.tool;
  const portfolioOpen = tool('portfolio')?.status === 'live' && t.id !== 'portfolio';
  // Somewhere useful to go next: the project's home, the portfolio, or (for admins on a new site) Integrations.
  const next = ctx.project ? [`#/p/${ctx.project.id}/home`, 'Back to project home']
    : portfolioOpen ? ['#/portfolio', 'Back to portfolio']
      : can('integrations', 'admin') && t.id !== 'integrations' ? ['#/c/integrations', 'Set up integrations'] : null;
  mount(ctx.main, html`<div class="page">
    ${pageHead(ctx, {})}
    <div class="panel uc-page">
      <div class="tape tape-top"><span>UNDER CONSTRUCTION</span></div>
      <div class="uc-cone" style="width:64px;height:64px;border-radius:50%;display:grid;place-items:center;background:var(--warn-soft);color:#D98A00;margin-top:30px">${raw(icon('construction', 32))}</div>
      <h2 style="font-size:28px">${t.name}: to be implemented</h2>
      <p class="muted" style="max-width:520px">${t.blurb} ${waitingNote(t)}</p>
      ${t.source !== 'ajaxos' && !t.waiting_for?.length ? html`<span class="pill plain">${raw(icon('plug', 13))}Data source: ${sourceLabel(t.source)}</span>` : ''}
      ${next ? html`<a class="btn btn-primary" style="margin-top:8px" href="${next[0]}">${next[1]}</a>` : ''}
    </div></div>`);
}
