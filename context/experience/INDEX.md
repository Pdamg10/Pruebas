# Experience Index

> Searchable index of lessons, pitfalls, and reusable patterns for **Love**.
> Format: keyword | file | summary

## By Domain

| Keywords | File | Summary |
|----------|------|---------|
| opencv, cv2, pyqt6, qt, plugin, crash, wayland, xcb, rose_3d | lessons/opencv-pyqt6-qt-plugin-collision.md | Save and restore `QT_QPA_PLATFORM_PLUGIN_PATH` around `import cv2` so OpenCV's bundled Qt5 plugin never breaks PyQt6 startup. |
| snapshot, headless, offscreen, testing, qt, bloom, mp4, video | lessons/headless-snapshot-and-frame-export.md | Verify PyQt6 scenes deterministically without a display using `QT_QPA_PLATFORM=offscreen` with `LOVE_SNAPSHOT`, `BLOOM_EXPORT_FRAMES`, or `python/rose_3d.py --headless`. |
| cyber-page, url, base64, utf8, decodeURIComponent, btoa, share | lessons/cyber-page-url-utf8-decode.md | Pair `btoa(encodeURIComponent(JSON.stringify(...)))` with `JSON.parse(decodeURIComponent(atob(...)))` so Spanish accents in shared Cyber Page links parse cleanly. |

## Recent Reports

| Date | File | Topic |
|------|------|-------|
| 2026-12 | reports/2026-12-pruebas-merge.md | Unified `Love` with `Pdamg10/Pruebas` history, organized into `python/`, `web/`, `apps/cyber-page/`, added root gallery `index.html`, and synced AIEF memory. |
| 2026-12 | reports/2026-12-aief-adoption.md | Initial AIEF L3 activation, codebase audit, and Python-native validator bootstrap for Love. |
