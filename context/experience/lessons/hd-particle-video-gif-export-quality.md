# Lesson: Preserving Sharp Particle Shapes in HD Video, GIF, and Image Exports

## Context
Users exporting particle-heavy scenes (`web/rose_3d.html`, `web/neo_galaxia.html`, `web/corazon_3d.html`, `web/lirio_arana.html`, `web/loto.html`, ASCII scenes, and `python/rose_3d.py`) reported blurry, low-resolution outputs where fine shapes and particle silhouettes became indistinct.

## Root Causes Found
1. **H.264 Baseline Profile + low bitrate (`web/shared/scene-ui.js`):** Prioritizing `avc1.42E01E` (Baseline L3.0 — no CABAC, no 8×8 DCT) at `2.8–4.5 Mbps` crushed high-frequency bright particles over black backgrounds into macroblocks.
2. **Long-edge-only resolution capping destroyed portrait exports:** Capping `maxDim = 960` (video) and `540` (GIF) on the long edge shrank `9:19.5` phone exports down to `~444×960` (video) and `~250×540` (GIF).
3. **Unweighted GIF Median-Cut + 5-bit LUT without dithering:** Scenes are 80–90% black background, so `total * maxSpan` spent most of the 256 palette slots on dark background shades while bright particles lost color fidelity; `pixelStep = 4` skipped 1–2 px particles altogether.
4. **Low internal canvas / offscreen cache resolutions:** `web/rose_3d.html` ignored DPR and capped its Z-buffer to `maxH = 760`; `web/neo_galaxia.html` baked its spiral into `720×720`; `web/corazon.html` and `web/sunflower.html` baked static caches at `1×`; `web/corazon_3d.html` used `48×48` heart sprites; `python/rose_3d.py` used legacy `mp4v` (MPEG-4 Part 2) and fixed `2×2` splats even at `1080×1920`.
5. **Avoid double CPU rasterization during video recording:** Adding a custom `drawVideoFrame` that re-rasterized 79,700 CPU particles at 2.1M px while `requestAnimationFrame` was already rendering `liveSurface` stalled headless/software frames down to ~1.5 FPS.

## Durable Solution & Invariants
1. **Video (`web/shared/scene-ui.js`):** Prioritize H.264 High Profile (`avc1.640032` → `64002A` → `640028` → `64001F`) → Main Profile (`4D4028`/`4D401F`) → Baseline fallback with try-loop instantiation; size by **pixel-area budget** (`maxLong = 1920`, `maxArea = 2.1M px` desktop; `1440` / `1.15M px` mobile) and area-proportional bitrate (`10–16 Mbps` desktop, `6–9.5 Mbps` mobile).
2. **GIF (`web/shared/scene-ui.js`):** Area-based sizing (`440k px` / `960 px` desktop @ 15 FPS, `270k px` / `760 px` mobile @ 14 FPS), perceptual brightness+saturation histogram weighting (`score = total^0.55 * maxSpan`), 6-6-6 Redmean LUT (`262k` entries), gentle Bayer 4×4 dithering on non-black pixels (`r+g+b > 24`), and chunked byte writer for lower RAM overhead.
3. **Particle Sharpness & Supersampled Caches:**
   - Scale particle splats proportionally to focal length / resolution (`web/rose_3d.html` and `python/rose_3d.py`) so high-res renders stay velvety without dark pinholes.
   - Keep `getImageCanvas()` native 2K (`1920 px`) for static photos in `web/rose_3d.html`, but let live Video/GIF capture read the already-rendered `<canvas>` (no double CPU rasterization).
   - Supersample one-time offscreen caches (`2×`: `neo_galaxia` `1440×1440`, `corazon` `2×`, `sunflower` `2×`) and pre-rendered sprites (`64–96 px` for heart/glow/bokeh/pollen/rain-head sprites) — zero extra per-frame GPU cost.
   - Use `ffmpeg` (`libx264 -profile:v high -crf 18 -maxrate 24M -bufsize 48M -pix_fmt yuv420p -movflags +faststart`) in `python/rose_3d.py` with automatic `cv2.VideoWriter` fallback.

## Verification
- Verified headless Chromium exports (0 runtime errors): Rosa 3D PNG (1920×1200), Neo Galaxia PNG (2560×1600), Corazón 3D PNG (2560×1600), Rosa 3D GIF (839×525), Rosa 3D MP4 (H.264 High Profile 1832×1146), and `python/rose_3d.py` H.264 High Profile 1080×1920 @ 60 FPS.
