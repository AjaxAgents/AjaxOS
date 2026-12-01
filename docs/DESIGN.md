# AjaxOS design system

Procore's structure (top bar, project/tool pickers, tool pages with registers and detail panels), dressed in Ajax's
own colours. Professional and quiet; the information is the interface.

## Colour

| Token | Light | Use |
|---|---|---|
| `--ajax` | `#0133A2` | Ajax royal blue (from the lock logo): primary buttons, links, active states, focus rings |
| `--chrome` | `#0C1A3A` | The top bar: a deep navy cut from the same blue |
| `--canvas` / `--surface` | `#EEF1F5` / `#FFFFFF` | Page background / panels |
| `--line`, `--text`, `--muted` | steel greys | Rules and text |
| `--crit` | `#C42B2B` | Critical path, overdue, failed - **only** when it means that |
| `--warn` | `#9A6400` | At risk, needs review |
| `--ok` | `#16794A` | Passed, approved, on track |
| `--hazard` | `#FFC61A` + black | Under Construction tape only |

Dark theme: same tokens, re-stepped (`[data-theme="dark"]` in `tokens.css`).

### Chart colours

Series colours carry identity only and were validated for colour-blind separation and contrast with the dataviz
palette validator (light: `#2E66D6, #00A88A, #8A6BE8`; dark: `#4D7CE8, #00A888, #9887EF` - all checks pass).
Planned / baseline series are always grey **and dashed** (`--series-ref`). One y-axis per chart; 2px lines;
rounded bar tops; legends whenever there are 2+ series; hover tooltips everywhere.

## Type

- **Barlow Semi Condensed** (500-700) - page titles, project numbers, big figures. The narrow, upright letterforms
  read like jobsite signage and fit large numbers into small tiles.
- **Inter** (variable) - everything else, with tabular numerals in tables so columns of money line up.
- Both are bundled in `static/fonts` (SIL Open Font License). Sentence case everywhere; no all-caps labels.

## Shape and motion

- Radius grows with size: 3px chips, 5px inputs/buttons, 8px panels, 12px modals and drawers.
- Motion answers an action: popovers fade in (120ms), drawers slide (200ms), modals scale up slightly. Page loads get
  one short rise. `prefers-reduced-motion` turns it all off.

## Signature elements

- **Blueprint banners** - each project's card and home banner is a drafting grid tinted by the project's hue.
- **Hazard tape** - anything not built yet carries black-and-yellow tape: a striped marker in menus and a taped
  popup when clicked (`underConstruction()` in `js/ui/overlay.js`, or `data-uc` on any button).

## Components (in `static/js/ui`)

| Component | Notes |
|---|---|
| `DataTable` | Search, filters (chips), group by, sortable headers, column chooser with drag reorder, totals row, remembered per person. |
| `openDrawer` | Right-hand detail panel for one record; Esc closes. |
| `openModal`, `formModal` | Dialogs; forms described as data, required-field checks, server errors shown inline. |
| `popover`, `menu` | Anchored dropdowns that flip when there's no room below. |
| `toast` | Bottom-centre confirmation; the same verb as the button that caused it ("Saved", "Booked"). |
| `lineChart`, `barChart`, `segmentBar`, `sparkline` | Dependency-free SVG, responsive, with tooltips. |
| `sortable` | Pointer-based drag-and-drop for lists and grids (rail pins, widgets, columns). |
