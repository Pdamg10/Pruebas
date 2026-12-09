# Mobile & Tablet Responsive Editor Drawers & Export Menu

## Context
Four web scenes (`web/cyber_page.html`, `web/lirio_arana.html`, `web/loto.html`, `web/neo_galaxia.html`) expose slide-out `Editar` drawers alongside the shared top bar (`.love-top-bar`: `← Galería` + `Descargar ▾`) and bottom `.controls` from `web/shared/scene-ui.css`.

## Problem
On narrow phones (`360×740`), landscape phones (`740×360`), and tablets (`768×1024`):
1. **Drawer z-index collision:** `web/cyber_page.html` and `web/lirio_arana.html` set `.editor-drawer { z-index: 9995 }`, underneath `.love-top-bar` (`9999`) and `.controls` (`9998`), so opening `Editar` rendered `← Galería`, `Descargar ▾`, and bottom controls on top of the drawer header and bottom buttons.
2. **Download menu right-edge clipping:** `.love-export-menu` used `position: absolute; left: 0; min-width: 256px` inside `.love-export-wrap` (already offset ~114 px right of `← Galería`), overflowing past `360 px` viewports and cutting off the `Personalizado` `Grabar` button.
3. **Drawer overflow & cramped grids:** Missing `height: 100dvh`, `min-height: 0`, `overscroll-behavior: contain`, and `minmax(0, 1fr)` / 3-column mobile fallback for `.chip-grid-5` caused horizontal clipping or hard-to-reach bottom controls on mobile.

## Durable Solution
1. **Enforce a single z-index contract across `web/shared/scene-ui.css` and all editor scenes:**
   - `.controls` (`9998`) < `.love-top-bar` (`9999`) < `.love-export-menu` (`10005`) < `.drawer-backdrop` (`10008`) < `.editor-drawer` (`10010`) < `.edit-trigger` (`10015`) < `.share-modal` / `.toast` (`10025`).
2. **Mobile fixed export menu (`@media (max-width: 640px)` in `web/shared/scene-ui.css`):** Switch `.love-export-menu` to `position: fixed; left: 10px; right: 10px; max-width: 360px` with safe-area insets and compact `.love-top-bar` / `.edit-trigger` padding so all 3 top pills never collide even at `360 px`.
3. **Consistent drawer structure in all 4 editor scenes:** Fixed `height: 100dvh`, non-shrinking `.drawer-header` (with `96–104 px` right clearance for `Cerrar`), scrollable `.drawer-scroll`/`.drawer-body` with `flex: 1; min-height: 0; overscroll-behavior: contain; padding-bottom: calc(36px + env(safe-area-inset-bottom))`, `width: 100vw` on `< 640px`, and `.chip-grid-5` → 3 columns on mobile.

## Verification
Verified via headless Chromium DOM geometry & screenshot checks across `phone (360×740)`, `landscape (740×360)`, and `tablet (768×1024)` for `web/cyber_page.html`, `web/lirio_arana.html`, `web/loto.html`, `web/neo_galaxia.html`, `web/Para_Ti.html`, and `web/aleatorio.html` — 18/18 viewports passed with 0 collisions, 0 horizontal overflows, and full bottom scroll reachability.
