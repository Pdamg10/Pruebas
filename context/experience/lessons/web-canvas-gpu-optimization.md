# Lesson: Eliminating Web Canvas GPU/CPU/RAM Bottlenecks

## Problem
Users on integrated-GPU laptops experienced high GPU/CPU usage and fan spin when browsing `index.html` or running heavy `web/*.html` scenes.

## Root Causes Found
1. **CSS `backdrop-filter: blur()` over 60 FPS `<canvas>`:** `index.html` placed 23 elements (`17` `.card` + filters + hero pills) with `backdrop-filter: blur(10px..14px)` above `#ambientCanvas`, plus `background-attachment: fixed` and `.hero-aura { filter: blur(22px) }`. Likewise, `web/shared/scene-ui.css` and `web/cyber_page.html` applied `backdrop-filter` over live Canvas scenes, forcing repeated compositor blur readbacks 60 times/second.
2. **Per-frame `createRadialGradient()` GC storm:** Particle loops in `index.html`, `web/lirio_arana.html`, `web/loto.html`, and `web/sunflower.html` allocated 54–135 `CanvasGradient` objects every frame (3,000–8,000/s).
3. **High-draw-call static/spinning layers:** `web/neo_galaxia.html` issued ~4,340 individual `arc()+fill()` calls per frame even after galaxy formation completed; `web/corazon.html` ran ~120 `ctx.shadowBlur + fillText()` calls per frame during its infinite heartbeat; `web/cyber_page.html` ran `shadowBlur = 14` on every Matrix column head.
4. **Unthrottled ASCII `fillText` & background tabs:** `web/vela.html` and `web/peces_koi.html` rendered thousands of `fillText()` cells at 60 FPS with `dpr = 2` and repeated `fillStyle` strings; scenes did not skip rendering when `document.hidden` or `paused`.

## Durable Solution & Invariants
1. **Never stack `backdrop-filter: blur()` above animated `<canvas>` elements:** Use clean translucent dark surfaces (`rgba(..., 0.84..0.96)`) with subtle borders/highlights instead.
2. **Pre-render glow/particle sprites (`32×32` or `48×48` offscreen canvases):** Stamp sprites via `ctx.drawImage()` + `ctx.globalAlpha` instead of allocating `createRadialGradient()` inside particle loops; rebuild sprites only when user-editable colors change.
3. **Pre-bake completed complex geometry to offscreen canvases:** Bake `web/neo_galaxia.html` into a `720×720` `galaxySprite` once `elapsed >= 6.45` (1 rotated `drawImage` per frame) and bake `web/corazon.html` into `heartCacheCanvas` once all words settle.
4. **Cap DPR, throttle dense ASCII grids, and honor `document.hidden` / `paused`:** Cap DPR at `1.25–1.5`, run dense ASCII loops (`web/vela.html`, `web/peces_koi.html`, `web/cyber_page.html`) at ~36–40 FPS with quantized `fillStyle` caching, and short-circuit `requestAnimationFrame` when `document.hidden` or paused with no active interactive particles.

## Verification
- Headless Chromium audit across `index.html` and 13 optimized scenes confirmed `0` runtime errors and low JS heap (`0.9–2.3 MB` across all pages) with visual parity verified by screenshots.
