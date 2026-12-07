# Design Phase — Love

Use this phase for new scenes, rendering pipeline changes, or refactors touching `> 2` files. Skip for isolated bug fixes or pure docs/config updates.

## Design Guidelines
1. **Rendering & Performance Budget (`60 FPS` / `~16 ms`):**
   - Vectorize field calculations (noise, glow grids, particle projections) in NumPy; never introduce nested per-pixel Python loops in `paintEvent` or tick handlers.
   - Keep Gaussian bloom downscaled when working with high-res frames (e.g., 1/4-res blur in `python/rose_3d.py` or Pillow blur caches in `python/bloom.py`).
2. **Qt & Native Interop Safety:**
   - Guard `QT_QPA_PLATFORM_PLUGIN_PATH` around `import cv2` in any file using both OpenCV and PyQt6.
   - Ensure every `QImage` created from raw bytes or NumPy arrays preserves buffer lifetime or calls `.copy()`.
3. **Controls & Headless Contract:**
   - Support standard controls (`Space` pause/resume, `R` restart, `Esc` close on desktop, `Click` / mouse interactivity where applicable).
   - Provide `LOVE_SNAPSHOT=<t>:<path.png>` (or `--headless` for video exporters) in every new PyQt6 scene.
4. **Web Gallery & Counterparts:**
   - Keep `index.html` and new `web/*.html` scenes self-contained (inline CSS + JS + `<canvas>`, zero external URLs/CDNs unless explicitly needed) and register new scenes in `index.html`.
