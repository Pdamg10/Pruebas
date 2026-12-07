# Lesson: Avoid External JS CDNs (`skypack.dev`) & Preserve Gallery Return Position

## Context
1. Legacy 3DKokoro imported Three.js via `import * as THREE from "https://cdn.skypack.dev/three@0.136.0"`. Because `skypack.dev` fails/blocks reliably (and ES module remote imports break under `file://`), the scene rendered a completely black screen.
2. Returning from any scene to `index.html` via either `← Galería` or the browser's Back button reset scroll position to the top and lost the active category filter.

## Verified Solutions
1. **Zero-dependency 3D Canvas (`web/corazon_3d.html`):** Replaced the Skypack Three.js dependency with a self-contained Canvas 2D 3D renderer (faceted diamond heart mesh with Phong flat-shading + Z-sort, 3D heart-contour particle cloud, and 60 blinking floating hearts) that never depends on any external CDN.
2. **Unified Back & Scroll/Filter Restoration (`index.html` + `web/shared/scene-ui.js`):**
   - `index.html` sets `history.scrollRestoration = 'manual'`, persists `{ scrollY, filter }` to `sessionStorage` (`love_gallery_state`) on scroll, filter changes, card clicks, and `pagehide`, and restores both on initial load and `pageshow` (covering both BFCache and full reload).
   - `web/shared/scene-ui.js` intercepts `← Galería` clicks and calls `window.history.back()` when `document.referrer` matches the gallery (preventing duplicate history entries while falling back cleanly to `../index.html` for direct/new-tab opens).
