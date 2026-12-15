# Architecture — Love

## High-Level Structure

`Love` (unified with `Pdamg10/Pruebas`) follows a **target-organized multi-format creative coding architecture** separating desktop Python scenes (`python/`), standalone browser scenes (`web/` + root `index.html` gallery), and a self-contained React/Vite mini-app (`apps/cyber-page/`).

```text
Love/
├── README.md                         ← Repository overview, catalog, and usage guide
├── favicon.svg / favicon.ico / apple-touch-icon.png
│                                     ← Brand emblem (SVG master, multi-res ICO 16–256px, 180px PNG)
├── index.html                        ← Root Hub linking the 4 themed category pages (22 scenes total)
├── {botanica,corazones,cosmos,ascii}.html
│                                     ← Dedicated themed category views fed by `web/shared/gallery-data.js`
├── love_offline.html                 ← Single-file offline portable bundle
├── python/
│   ├── love_core.py                  ← Shared Python core (math/easing, heart geo, import_cv2_safe, run_scene_app)
│   ├── bloom.py                      ← Reusable botanical rendering & multi-scale optical glow engine
│   ├── sunflower.py                  ← Declarative consumer of bloom.py (`scene`, `glow`)
│   ├── {lilium_orientalis,sakura_3d,snowman_code,heart_star,espiral_flor,lirio_arana,loto,neo_galaxia,corazon_3d,flor,cyber_page,para_ti,aleatorio}.py
│   │                                 ← PyQt6 desktop scenes completing 22/22 1:1 parity with `web/*.html`
│   ├── {carta,corazon,corazon_mariposas,gatito,peces_koi,vela}.py
│   │                                 ← Standalone PyQt6 desktop interactive scenes (60 FPS)
│   ├── rose_3d.py                    ← 3D particle engine (NumPy + OpenCV) + PyQt6 viewer + MP4 export
│   └── kokoro.py                     ← Matplotlib parametric heart animation (merged from Pruebas)
├── web/
│   ├── shared/
│   │   ├── gallery-data.js           ← Single source of truth for categories & all 22 scenes
│   │   ├── gallery-ui.{css,js}       ← Themed Hub + category pages layout & per-category ambient canvas
│   │   ├── scene-ui.css              ← Shared floating smart-back bar, multi-format export menu & .controls styles
│   │   └── scene-ui.js               ← LoveSceneUI dashboard, category-aware back button, HD exporter & LoveMath
│   ├── {rose_3d,sunflower,carta,corazon,corazon_mariposas,gatito,peces_koi,vela,kokoro}.html
│   │                                 ← Zero-dependency single-file HTML5 Canvas scenes (Python parity)
│   ├── cyber_page.html               ← Zero-dependency standalone browser port of apps/cyber-page/
│   └── {lilium_orientalis,sakura_3d,snowman_code,heart_star,espiral_flor,lirio_arana,loto,neo_galaxia,corazon_3d,Flor,Para_Ti,aleatorio}.html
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
- **Dual execution modes:** Interactive PyQt6 window (`QImage(..., Format_BGR888)`) or headless/live MP4 export (`--save`, `--duration`, `--size`, `--headless`) via `_Mp4Writer` (`ffmpeg` H.264 High Profile `CRF 18` + `-maxrate 24M` + `+faststart` with automatic fallback to `cv2.VideoWriter` `mp4v`) and resolution-adaptive particle splatting (`3×3` near / `2×2` far at `h >= 1400`).
- **Critical invariant:** Saves and restores `QT_QPA_PLATFORM_PLUGIN_PATH` around `import cv2` so OpenCV's bundled Qt5 plugin path never hijacks PyQt6.

### 6. Multi-Page Themed Web Gallery (`index.html` + 4 Category Pages), Standalone Scenes (`web/`), and `apps/cyber-page/`
- `index.html` serves as the root Hub directing users to 4 dedicated themed pages (`botanica.html`, `corazones.html`, `cosmos.html`, `ascii.html`), all powered by one shared catalog (`web/shared/gallery-data.js`) and themed renderer (`web/shared/gallery-ui.{css,js}`) linking all 22 `web/*.html` scenes without duplicating HTML/CSS. `web/shared/scene-ui.js` maps each scene filename to its owning category page so `← <Categoría>` returns users directly to their section.
- **Full-Viewport Adaptive, HD Particle Sharpness & Low-Overhead Rendering (`index.html`, `web/*.html`, `web/shared/scene-ui.{css,js}`):** Every Canvas scene separates **aspect-locked hero geometry** from **normalized `[0..1]` full-viewport ambient layers** and anchors stems to the real bottom edge (`yBottom`). To keep integrated-GPU laptops cool while preserving crisp shapes in particle scenes and exports, `index.html` and shared UI avoid `backdrop-filter` over live `<canvas>`, pre-rendered glow/heart/bokeh/pollen sprites run at HD `64–96 px` (`0` per-frame `createRadialGradient()` allocations), settled offscreen caches (`web/neo_galaxia.html` `1440×1440`, `web/corazon.html` `2×`, `web/sunflower.html` `2×`) bake once at supersampled resolution, dense ASCII scenes (`web/vela.html`, `web/peces_koi.html`, `web/cyber_page.html`, `web/carta.html`, `web/gatito.html`) use DPR `1.5` at ~36–40 FPS, and all animation loops skip rendering when `document.hidden` or paused. `web/rose_3d.html` renders with DPR `<= 2`, focal-scaled particle splats, fast `Uint32Array` clears, live buffer up to `1080 px` (`1.1M px`) for smooth 30 FPS capture, and native 2K (`1920 px`) static photo export via `registerExporter`. `web/espiral_flor.html` precomputes the 180-step Turtle spiral onto a 2× supersampled transparent layer (`1680×1680`) for smooth GPU rotation and dual-scale bloom (`1/4` + `1/8` res), paired with a palette-matched radial backdrop, `96×96` pre-rendered star/bokeh/orbital/pen-spark sprites, and a responsive `Editar` drawer (8 presets, Rainbow HSV or 3-tone custom gradient). `web/heart_star.html` renders the classic 6×7 star-heart constellation (`14` or `28` nodes) using `96×96` pre-rendered faceted 5-point star, diffraction flare, and glow sprites + dual-scale optical bloom (`1/4` + `1/8` res), shooting stars, and a responsive `Editar` drawer (6 cosmic palettes + geometry/color/bloom/motion controls).
- **Shared Unified Popup Studio Modal (`web/shared/scene-ui.{css,js}`):** All 22 scenes keep the viewport uncluttered with only two compact top corner pills (`← <Categoría>` top-left + `✦ Menú` top-right). Opening `✦ Menú` displays a centered glass modal (PC/tablet) or safe-area bottom-sheet (phone `<= 640px`) that adopts `#editorDrawer`, `.phase-bar`, `.controls`, and lightweight `LoveSceneUI.registerEditor()` panels alongside the universal `⬇ Descargar` tab (HTML, PNG/JPG/WebP, GIF, Video/Audio-Video), closing automatically before any capture.
- `scripts/build_portable.py` generates `love_offline.html`, embedding the multi-category Hub (`index.html` + `web/shared/gallery-{data,ui}.js` + `web/shared/gallery-ui.css` with live SPA category navigation), all 22 scenes discovered from `web/shared/gallery-data.js`, deduplicated `web/shared/scene-ui.{css,js}`, and inline local scene assets (`web/assets/snowman_audio_data.js`) in strict JSON, launching scenes inside a fullscreen `srcdoc` iframe viewer (with `postMessage` bridge for `← <Categoría>`, standalone `.html` downloads, raw binary `Blob` downloads for `.mp4`/`.gif`, PNG/JPG/WebP data-URL downloads, standalone dedicated HTML exports, `Esc`, and mobile Back button via `history.pushState`/`popstate`). This bypasses Android/iOS `content://` and `file://` restrictions on relative HTML links.

## Architectural Risks & Boundaries
- **GitHub 100 MB file limit:** `rosa.mp4` (`~151 MB`) MUST remain excluded via `.gitignore` (it is regenerable with `python/rose_3d.py`).
- **Shared modules discipline:** Reusable Python math/Qt/cv2 helpers belong in `python/love_core.py`, and shared web navigation/dashboard UI belongs in `web/shared/scene-ui.css` + `web/shared/scene-ui.js` — avoid copy-pasting boilerplate into new scenes.
- **Buffer lifetime with `QImage`:** Wrapping NumPy/bytes memory in `QImage` requires holding a reference to the backing buffer during `QPainter.drawImage` or calling `.copy()`.
- **Dual-target drift:** Updating visual tuning or controls in a `python/*.py` file without updating its paired `web/*.html` file (or vice versa) causes parity drift; track intentional divergences in `context/business/domain-model.md`.
