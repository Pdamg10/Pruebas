# Experience Index

> Searchable index of lessons, pitfalls, and reusable patterns for **Love**.
> Format: keyword | file | summary

## By Domain

| Keywords | File | Summary |
|----------|------|---------|
| opencv, cv2, pyqt6, qt, plugin, crash, wayland, xcb, rose_3d | lessons/opencv-pyqt6-qt-plugin-collision.md | Save and restore `QT_QPA_PLATFORM_PLUGIN_PATH` around `import cv2` so OpenCV's bundled Qt5 plugin never breaks PyQt6 startup. |
| snapshot, headless, offscreen, testing, qt, bloom, mp4, video | lessons/headless-snapshot-and-frame-export.md | Verify PyQt6 scenes deterministically without a display using `QT_QPA_PLATFORM=offscreen` with `LOVE_SNAPSHOT`, `BLOOM_EXPORT_FRAMES`, or `python/rose_3d.py --headless`. |
| cyber-page, url, base64, utf8, decodeURIComponent, btoa, share | lessons/cyber-page-url-utf8-decode.md | Pair `btoa(encodeURIComponent(JSON.stringify(...)))` with `JSON.parse(decodeURIComponent(atob(...)))` so Spanish accents in shared Cyber Page links parse cleanly. |
| corazon_3d, skypack, threejs, cdn, black-screen, scroll, back-button, bfcache | lessons/no-dead-cdn-threejs-skypack.md | Replaced dead `skypack.dev` Three.js import with zero-dep 3D Canvas (`web/corazon_3d.html`) and persisted gallery scroll + filter across both `← Galería` and browser Back. |
| mobile, android, ios, content-uri, file-not-found, offline, portable, bundle, srcdoc | lessons/mobile-local-html-portable-bundle.md | Build single-file `love_offline.html` via `scripts/build_portable.py` (SPA multi-category Hub + fullscreen `srcdoc` viewer + `postMessage` bridge + embedded AAC audio asset) so all 22 scenes work locally on phones without "Archivo no encontrado". |
| mediarecorder, video, mp4, fmp4, moof, faststart, gif, duration, captureStream, audio, aac, whatsapp, interleave, restart, t0, cfr, stutter, fps | lessons/web-mediarecorder-dom-canvas-duration.md | Zero-stutter WhatsApp-ready MP4 export: direct zero-copy `src.captureStream(60/30)`, drift-free phase-locked `recCanvas` fallback, CFR & A/V-safe `stts` regularization, 0.5 s interleaved fMP4→flat MP4 remuxer, direct AAC-LC (`mp4a.40.2`) injection, and 2-rAF `t = 0` restart across all 22 scenes. |
| snowman, lyrics, lrc, lrclib, id3, mp4, flac, ogg, trim, sync, song, audio | lessons/snowman-dynamic-lyrics-trim-sync.md | Dynamic song lyrics in Poema en Código (`web/snowman_code.html` + `python/snowman_code.py`): pure-JS ID3/MP4/FLAC/OGG tag reader + LRCLIB synced lyrics lookup + `.lrc`/`.txt` upload + live trim-window slicing (`[trimStart, trimStart + clipDuration]`) synced to the Web Audio hardware clock. |
| performance, gpu, cpu, ram, backdrop-filter, canvas, sprites, prebake, hidden, throttle | lessons/web-canvas-gpu-optimization.md | Eliminate `backdrop-filter` over live `<canvas>`, replace per-frame `createRadialGradient()`/`shadowBlur` with pre-rendered sprites, pre-bake settled galaxy/heart layers, cap DPR, throttle dense ASCII grids, and skip frames when `document.hidden` or paused. |
| mobile, tablet, responsive, drawer, editor, z-index, export-menu, safe-area | lessons/mobile-responsive-editor-drawers.md | Unify z-index layering (`controls < top-bar < export-menu < backdrop < editor-drawer < edit-trigger < modal`), pin `.love-export-menu` fixed within mobile viewports, and enforce `100dvh` / `min-height: 0` / safe-area scrollable drawers across all 4 editor scenes. |
| quality, hd, video, gif, particles, h264, high-profile, bitrate, median-cut, bayer, splat, rose_3d, supersample | lessons/hd-particle-video-gif-export-quality.md | Prioritize H.264 High Profile + 10–16 Mbps area-calibrated Full HD video, perceptual Median-Cut + 6-6-6 Redmean LUT + Bayer 4×4 GIF encoding, focal-scaled particle splats, 2× baked offscreen caches, and avoid double CPU rasterization in `drawVideoFrame`. |
| cyber_page, gif, video, png, mobile, tablet, modal, popup, studio, scaling, overflow, descuadrado, registerEditor | lessons/cyber-page-proportional-export-scaling.md | Scale 100% of custom Canvas card metrics with `scale` + 2-pass auto-fit + aspect-preserving cover crop for mobile GIF/video/PNG exports, and unify all scene editing, controls & downloads inside a responsive Popup Studio Modal (`✦ Menú`) leaving the viewport uncluttered. |

## Recent Reports

| Date | File | Topic |
|------|------|-------|
| 2026-12 | reports/2026-12-category-gallery-and-new-scenes.md | Multi-page themed category gallery (`botanica`, `corazones`, `cosmos`, `ascii`), `neo_galaxia` Cenital Mode 2, and 3 new 1:1 scenes (`lilium_orientalis`, `sakura_3d`, `snowman_code` — 22 total). |
| 2026-12 | reports/2026-12-shared-core-and-flor-upgrade.md | Extracted `python/love_core.py` & `web/shared/scene-ui.{css,js}`, deduplicated all Python/Web scenes, and redesigned `web/Flor.html` as a growing flower. |
| 2026-12 | reports/2026-12-pruebas-merge.md | Unified `Love` with `Pdamg10/Pruebas` history, organized into `python/`, `web/`, `apps/cyber-page/`, added root gallery `index.html`, and synced AIEF memory. |
| 2026-12 | reports/2026-12-aief-adoption.md | Initial AIEF L3 activation, codebase audit, and Python-native validator bootstrap for Love. |
