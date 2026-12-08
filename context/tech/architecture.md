# Architecture — Love

## High-Level Structure

`Love` (unified with `Pdamg10/Pruebas`) follows a **target-organized multi-format creative coding architecture** separating desktop Python scenes (`python/`), standalone browser scenes (`web/` + root `index.html` gallery), and a self-contained React/Vite mini-app (`apps/cyber-page/`).

```text
Love/
├── README.md                         ← Repository overview, catalog, and usage guide
├── index.html                        ← Root zero-dependency web gallery linking all 17 web scenes
├── love_offline.html                 ← Single-file offline portable bundle (all 17 scenes embedded)
├── python/
│   ├── love_core.py                  ← Shared Python core (math/easing, heart geo, import_cv2_safe, run_scene_app)
│   ├── bloom.py                      ← Reusable botanical rendering & multi-scale optical glow engine
│   ├── sunflower.py                  ← Declarative consumer of bloom.py (`scene`, `glow`)
│   ├── {lirio_arana,loto,neo_galaxia,corazon_3d,flor,cyber_page,para_ti,aleatorio}.py
│   │                                 ← PyQt6 desktop scenes completing 17/17 1:1 parity with `web/*.html`
│   ├── {carta,corazon,corazon_mariposas,gatito,peces_koi,vela}.py
│   │                                 ← Standalone PyQt6 desktop interactive scenes (60 FPS)
│   ├── rose_3d.py                    ← 3D particle engine (NumPy + OpenCV) + PyQt6 viewer + MP4 export
│   └── kokoro.py                     ← Matplotlib parametric heart animation (merged from Pruebas)
├── web/
│   ├── shared/
│   │   ├── scene-ui.css              ← Shared floating "← Galería", multi-format export menu & .controls styles
│   │   └── scene-ui.js               ← LoveSceneUI dashboard, universal HTML/PNG/JPG/WebP/GIF/Video exporter & LoveMath
│   ├── {rose_3d,sunflower,carta,corazon,corazon_mariposas,gatito,peces_koi,vela,kokoro}.html
│   │                                 ← Zero-dependency single-file HTML5 Canvas scenes (Python parity)
│   ├── cyber_page.html               ← Zero-dependency standalone browser port of apps/cyber-page/
│   └── {lirio_arana,loto,neo_galaxia,corazon_3d,Flor,Para_Ti,aleatorio}.html
│                                     ← Additional editable/browser scenes (Canvas 2D / 3D HTML5)
├── apps/
│   └── cyber-page/                   ← React 19 + TypeScript + Vite 7 + Tailwind + Radix UI app
├── scripts/
│   ├── aief.py                       ← Python-native AIEF L3 doctor & reference validator
│   └── build_portable.py             ← Single-HTML offline gallery bundler (`love_offline.html`)
├── .gitignore                        ← Excludes .venv/, __pycache__/, *.mp4, node_modules/, dist/
└── AGENTS.md + context/ + workflow/ + docs/standards/
```

## Rendering & Application Pipelines

### 1. Declarative Botanical Engine (`python/bloom.py` → `python/sunflower.py`)
- **API:** `scene(bg=...)` builds a declarative specification (`_StemSpec`, `_LeavesSpec`, `_PetalSpec`, `_SeedSpec`); `glow(scene_obj, intensity).render()` launches `_BloomCanvasWidget`. Because both live inside `python/`, running `.venv/bin/python python/sunflower.py` automatically resolves `from bloom import scene, glow`.
- **Pipeline:** `_BloomRenderer` renders logical coordinates (`1000×1080`) onto `QImage(Format_ARGB32_Premultiplied)`, runs multi-scale Pillow Gaussian blur (`ImageFilter.GaussianBlur`) composited via NumPy for real optical bloom, and draws the composited frame at ~60 FPS (`QTimer(16)`).
- **Headless hook:** `BLOOM_EXPORT_FRAMES` env var enables offscreen frame export.

### 2. Vectorized ASCII & Glow Widgets (`python/carta.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`)
- **Grid-driven rendering:** Character/light fields (`COLS × ROWS`) are computed in NumPy arrays (including vectorized value noise / fBm fire in `python/vela.py` and glow fields in `python/peces_koi.py`) and transferred via `QImage` / `QPainter`.
- **Optical glow:** `python/peces_koi.py` and `python/corazon_mariposas.py` combine PyQt6 offscreen buffers with Pillow blur + NumPy blending; `G` toggles glow live.
- **Headless hook:** `LOVE_SNAPSHOT=<seconds>:<output.png>` renders a deterministic frame into an offscreen `QImage` and exits without entering `app.exec()`.

### 3. Collision-Packed Typography (`python/corazon.py`) & Matplotlib Heart (`python/kokoro.py`)
- `python/corazon.py` uses parametric heart equations (`heart_point`, `point_in_heart`, `box_inside_heart`) with `QFontMetricsF` bounding boxes to pack 64 language strings without overlaps or adjacent duplicates.
- `python/kokoro.py` animates 45 arc-length-spaced `"I Love You"` nodes along a parametric heart using `matplotlib.animation.FuncAnimation` + dual glow/core text layers.

### 4. Sprite & Particle Scene (`python/corazon_mariposas.py`)
- Pre-renders detailed Morpho butterfly wing sprites (`build_wing_sprite`) into `QImage` buffers with venation detail, animated along cubic Bézier entry trajectories (`_eval_cubic`) into parametric heart arc positions (`heart_point_arc`), supporting `2×` interactive zoom.

### 5. Real-Time 3D Particle Renderer & Video Exporter (`python/rose_3d.py`)
- **Geometry:** Paul Nylander parametric rose petals (`52,000` particles), curved stem (`9,000`), left/right veined leaves (`9,500` + `8,000`), and luminous green helix (`1,200`) — `79,700` total particles.
- **Pipeline:** Vectorized 3D rotation + perspective projection (`CAMERA`), painter's depth Z-sort, BGR frame rasterization, and fast 1/4-resolution OpenCV Gaussian bloom (`cv2.GaussianBlur`).
- **Dual execution modes:** Interactive PyQt6 window (`QImage(..., Format_BGR888)`) or headless/live MP4 export (`--save`, `--duration`, `--size`, `--headless`) via `cv2.VideoWriter`.
- **Critical invariant:** Saves and restores `QT_QPA_PLATFORM_PLUGIN_PATH` around `import cv2` so OpenCV's bundled Qt5 plugin path never hijacks PyQt6.

### 6. Web Gallery (`index.html`), Standalone Scenes (`web/`), and `apps/cyber-page/`
- `index.html` acts as a zero-dependency root launcher (works via `python3 -m http.server 8000` or GitHub Pages) filtering and linking all 17 `web/*.html` scenes.
- **Full-Viewport Adaptive & Low-Overhead Rendering (`index.html`, `web/*.html`, `web/shared/scene-ui.css`):** Every Canvas scene separates **aspect-locked hero geometry** from **normalized `[0..1]` full-viewport ambient layers** and anchors stems to the real bottom edge (`yBottom`). To keep integrated-GPU laptops cool and JS heap under ~2.5 MB, `index.html` and shared UI avoid `backdrop-filter` over live `<canvas>`, particles/bokeh/Matrix heads use pre-rendered offscreen glow sprites (`0` per-frame `createRadialGradient()` allocations), `web/neo_galaxia.html` and `web/corazon.html` pre-bake settled geometry to offscreen caches, dense ASCII scenes (`web/vela.html` dynamic grid, `web/peces_koi.html`, `web/cyber_page.html`) cap DPR (`1.25`) and frame rate (`~36–40 FPS`) with quantized `fillStyle` caching, and all animation loops skip rendering when `document.hidden` or paused. `web/rose_3d.html` uses responsive focal `min(rh/960, rw/520)`, `web/loto.html` repositions its phase HUD on narrow screens (`< 680px`), and `web/kokoro.html` renders crisp DPR-scaled Canvas with balanced vertical heart framing.
- `web/rose_3d.html` uses typed `Float32Array` particle buffers + an `O(N)` per-pixel Z-buffer + 1/4-resolution GPU-filtered bloom pass to match `python/rose_3d.py` smoothly at 60 FPS in browsers.
- `web/cyber_page.html` provides a zero-build standalone dedication studio over a movie-grade Matrix digital rain engine (staggered grid-aligned column streams, white-hot glowing heads, phosphor trails, live shimmer, selectable katakana/Spanish/binary/romantic/custom-word charsets) where the message is always visible, all customizations live in a 4-tab drawer toggled from the top-right `Editar` button (`Texto`, `Tarjeta`, `Lluvia`, `Compartir`), and users can export lossless HD PNGs in 4 aspect ratios (`4:5`, `9:16`, `1:1`, `16:9`) or open/download a clean standalone dedicated page (`?data=...&view=1` or `.html`), while `apps/cyber-page/` keeps the React/Vite source (`apps/cyber-page/package.json`, `vite.config.ts`, `src/`).
- `scripts/build_portable.py` generates `love_offline.html`, embedding all 17 scenes plus deduplicated `web/shared/scene-ui.{css,js}` in strict JSON and launching scenes inside a fullscreen `srcdoc` iframe viewer (with `postMessage` bridge for `← Galería`, standalone `.html` downloads, raw binary `Blob` downloads for `.mp4`/`.webm`/`.gif`, PNG/JPG/WebP data-URL downloads, standalone dedicated HTML exports, `Esc`, and mobile Back button via `history.pushState`/`popstate`). This bypasses Android/iOS `content://` and `file://` restrictions on relative HTML links.

## Architectural Risks & Boundaries
- **GitHub 100 MB file limit:** `rosa.mp4` (`~151 MB`) MUST remain excluded via `.gitignore` (it is regenerable with `python/rose_3d.py`).
- **Shared modules discipline:** Reusable Python math/Qt/cv2 helpers belong in `python/love_core.py`, and shared web navigation/dashboard UI belongs in `web/shared/scene-ui.css` + `web/shared/scene-ui.js` — avoid copy-pasting boilerplate into new scenes.
- **Buffer lifetime with `QImage`:** Wrapping NumPy/bytes memory in `QImage` requires holding a reference to the backing buffer during `QPainter.drawImage` or calling `.copy()`.
- **Dual-target drift:** Updating visual tuning or controls in a `python/*.py` file without updating its paired `web/*.html` file (or vice versa) causes parity drift; track intentional divergences in `context/business/domain-model.md`.
