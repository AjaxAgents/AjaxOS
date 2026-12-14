// ============================================================================
// Drag-and-drop reordering for lists and grids (pinned tools, dashboard widgets,
// table columns).
//
// ELI5: press on an item and move the mouse a few pixels - a floating copy follows
// your pointer while the real item turns into a dashed "drop here" outline that
// jumps to wherever you're pointing. Let go and the list keeps the new order;
// `onEnd` receives the new list of ids so the caller can save it.
// Works with mouse, pen and touch (Pointer Events), and in any layout.
// ============================================================================

/**
 * Let people drag items in a list (or grid) into a new order with the mouse, finger or keyboard, then call onEnd with the
 * new order so it can be saved.
 */
export function sortable(container, { items = '[data-id]', handle = null, onEnd, enabled = () => true } = {}) {
  let drag = null;

  const onDown = (e) => {
    if (e.button !== 0 || !enabled()) return;
    const item = e.target.closest(items);
    if (!item || !container.contains(item)) return;
    if (handle && !e.target.closest(handle)) return;
    if (!handle && e.target.closest('button, a, input, select, textarea, [data-nodrag]')) return;
    drag = { item, startX: e.clientX, startY: e.clientY, active: false, pointerId: e.pointerId };
  };

  const begin = (e) => {
    const r = drag.item.getBoundingClientRect();
    const clone = drag.item.cloneNode(true);
    Object.assign(clone.style, { position: 'fixed', left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px`, margin: 0 });
    clone.classList.add('dragging');
    document.body.append(clone);
    drag.clone = clone;
    drag.dx = e.clientX - r.left;
    drag.dy = e.clientY - r.top;
    drag.item.classList.add('drop-ghost');
    drag.active = true;
    document.body.style.userSelect = 'none';
  };

  const onMove = (e) => {
    if (!drag) return;
    if (!drag.active) {
      if (Math.hypot(e.clientX - drag.startX, e.clientY - drag.startY) < 5) return;
      begin(e);
    }
    e.preventDefault();
    drag.clone.style.left = `${e.clientX - drag.dx}px`;
    drag.clone.style.top = `${e.clientY - drag.dy}px`;
    const under = document.elementFromPoint(e.clientX, e.clientY)?.closest(items);
    if (!under || under === drag.item || !container.contains(under)) return;
    const r = under.getBoundingClientRect();
    // Same row (grid) -> compare across; otherwise compare up/down.
    const sameRow = Math.abs(r.top - drag.item.getBoundingClientRect().top) < r.height / 2;
    const after = sameRow ? e.clientX > r.left + r.width / 2 : e.clientY > r.top + r.height / 2;
    under.parentNode.insertBefore(drag.item, after ? under.nextSibling : under);
  };

  const onUp = () => {
    if (!drag) return;
    const wasActive = drag.active;
    if (wasActive) {
      drag.clone.remove();
      drag.item.classList.remove('drop-ghost');
      document.body.style.userSelect = '';
      // Swallow the click that follows a drag so the item isn't "opened" by accident.
      const swallow = (ev) => { ev.stopPropagation(); ev.preventDefault(); };
      window.addEventListener('click', swallow, { capture: true, once: true });
      setTimeout(() => window.removeEventListener('click', swallow, { capture: true }), 50);
      const ids = Array.from(container.querySelectorAll(items)).map((n) => n.dataset.id);
      onEnd?.(ids);
    }
    drag = null;
  };

  container.addEventListener('pointerdown', onDown);
  window.addEventListener('pointermove', onMove, { passive: false });
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onUp);
  return () => {
    container.removeEventListener('pointerdown', onDown);
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('pointerup', onUp);
    window.removeEventListener('pointercancel', onUp);
  };
}
