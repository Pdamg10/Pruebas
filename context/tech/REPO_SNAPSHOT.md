# Repository Snapshot — Love

Verified snapshot of `/home/phame/Documentos/github/Love` after merging `Pdamg10/Pruebas` and organizing by target type.

## Environment & Runtime
- **Git repository:** Initialized from `https://github.com/Pdamg10/Pruebas.git` (`origin`, branch `main`, descending cleanly from `2e92a66 Initial commit`).
- **Python virtualenv:** `.venv` (`Python 3.14.8`).
- **Core Python libraries:**
  - `PyQt6` `6.12.0` (`Qt 6.12.0`)
  - `numpy` `2.5.4`
  - `Pillow` (`PIL`) `13.0.0`
  - `opencv-python` (`cv2`) `5.1.0`
  - `matplotlib` `3.11.2`
- **Web & Frontend:** Root `README.md`, zero-dependency gallery `index.html`, 19 standalone scenes in `web/`, plus React 19 + Vite 7 + Tailwind source in `apps/cyber-page/`.

## Organized Source Inventory

### Python Modules (`python/`, 21 files — 2 shared libs + 19 scenes matching `web/` 1:1)
| File | Lines | Primary Classes / Entry | Dependencies |
|------|-------|-------------------------|--------------|
| `python/love_core.py` | ~146 | Shared core: `clamp`, `lerp`, `ease_*`, `smoothstep`, `parametric_heart_xy`, `point_in_polygon`, `import_cv2_safe()`, `center_window()`, `run_scene_app()` | `PyQt6` (lazy), `cv2` (lazy) |
| `python/bloom.py` | 1,044 | `Scene`, `GlowEffect`, `_BloomRenderer`, `_BloomCanvasWidget`, `scene()`, `glow()` | `PyQt6`, `numpy`, `Pillow` |
| `python/corazon_mariposas.py` | 752 | `Butterfly`, `CorazonMariposasWidget`, `build_wing_sprite()`, `main()` | `PyQt6`, `numpy`, `Pillow` |
| `python/gatito.py` | 735 | `GatitoAsciiWidget`, `main()` | `PyQt6`, `numpy` |
| `python/peces_koi.py` | 618 | `PecesKoiWidget`, `main()` | `PyQt6`, `numpy`, `Pillow` |
| `python/flor.py` | ~570 | `FlorWidget` (seed → stem → veined leaves → 3-layer petals → pollen & butterflies) | `PyQt6` |
| `python/carta.py` | 500 | `CartaAsciiWidget`, `main()` | `PyQt6`, `numpy` |
| `python/rose_3d.py` | 499 | `Bloom`, `run_window()`, `run_video()`, `main()` | `numpy`, `cv2`, `PyQt6` |
| `python/vela.py` | 492 | `VelaAsciiWidget`, `main()` | `PyQt6`, `numpy` |
| `python/heart_star.py` | ~510 | `HeartStarWidget` (6×7 classic star-heart constellation, 14/28 stars `M`, 6 cosmic presets `1-6`, constellation filaments `C`, shooting stars, supernova click burst, `LOVE_SNAPSHOT`) | `PyQt6` |
| `python/espiral_flor.py` | ~386 | `EspiralFlorWidget` (180-step luminous spiral flower, 8 presets `1-8`, radial palette backdrop, stars/bokeh/orbital/click sparks, multi-layer glow, gentle spin `S`, `LOVE_SNAPSHOT`) | `PyQt6` |
| `python/lirio_arana.py` | ~535 | `LirioAranaWidget` (3-flower / 1-flower 3D bouquet on emerald fan stems converging at the bottom edge, 12 curled ribbon petals + 10 arching stamens per flower, float32 HDR bloom, 6 presets) | `PyQt6`, `numpy` |
| `python/loto.py` | ~410 | `LotoWidget` (34 golden-angle 137.5° 3D lotus petals, `01 seed.place()` → `02 petals.open()` → `03 light.bloom()`, wireframe + Pillow bloom, 6 presets) | `PyQt6`, `numpy`, `Pillow` |
| `python/corazon.py` | 397 | `WordItem`, `LoveHeartWidget`, `main()` | `PyQt6` |
| `python/cyber_page.py` | ~385 | `CyberPageWidget`, `_EditDialog` (Matrix Rain + 6 themes + 5 charsets + card editor) | `PyQt6` |
| `python/corazon_3d.py` | ~375 | `Corazon3DWidget` (3D faceted diamond heart + NumPy 3D heart/star particles) | `PyQt6`, `numpy` |
| `python/para_ti.py` | ~355 | `ParaTiWidget` (pastel pink interactive `PULSAR` button, 34 messages, heart bursts) | `PyQt6` |
| `python/neo_galaxia.py` | ~325 | `NeoGalaxiaWidget` (tilted neon spiral galaxy, 2–6 arms, golden core, cosmic dust, float32 HDR bloom, 6 presets) | `PyQt6`, `numpy` |
| `python/aleatorio.py` | ~300 | `AleatorioWidget` (parallax clouds, floating hearts, 30 random love bubbles) | `PyQt6` |
| `python/kokoro.py` | 98 | `FuncAnimation` parametric heart `"I Love You"` | `numpy`, `matplotlib` |
| `python/sunflower.py` | 17 | Declarative script importing `scene`, `glow` from `bloom` | `numpy`, `bloom` |

### Web Gallery & HTML5 Scenes (`index.html` + `web/`, 20 files)
| File | Lines | Title | Notes |
|------|-------|-------|-------|
| `index.html` | ~1,110 | Love — Galería de Escenas Generativas | Root zero-dependency gallery with ambient bokeh/starlight canvas, gradient hero, per-scene `--card-accent` spotlight cards, filters & scroll persistence (19 scenes) |
| `web/heart_star.html` | ~935 | Corazón de Estrellas — Constelación Luminosa | Classic 6×7 star-heart constellation (14/28 stars) with 6 cosmic palettes, `96×96` HD faceted star/flare/glow sprites, shooting stars, dual-scale optical bloom & responsive `Editar` drawer |
| `web/espiral_flor.html` | ~890 | Espiral de Flor — Geometría Luminosa Editable | 180-step Turtle spiral flower on 2× offscreen HD layer with 8 palettes (Rainbow, Ruby, Sapphire, Sakura, Amethyst, Sunset, Aurora, Cyber), Rainbow HSV / 3-tone gradient editor drawer, palette-matched radial backdrop, 96×96 star/bokeh/orbital/pen sparks & dual-scale optical bloom |
| `web/lirio_arana.html` | ~1,495 | Lirio de Araña — Higanbana 3D | 3-flower / 1-flower 3D luminous Spider Lily bouquet on cylindrical emerald fan stems anchored to bottom edge (12 curled ribbon petals + 10 fountain stamens per flower, misty moon, full-viewport stars/embers, 1/4+1/8-res bloom, 3D drag orbit & color editor drawer) |
| `web/loto.html` | ~595 | Loto Procedural — 137.5° en 3D | 34 golden-angle 3D lotus petals (`01 seed.place()` → `02 petals.open()` → `03 light.bloom()`), cyan orbital rings, wireframe + bloom, 3D drag orbit & full color/geometry editor drawer |
| `web/neo_galaxia.html` | ~555 | Neo Galaxia — Espiral Cósmica | Tilted neon spiral galaxy (golden core → magenta → electric blue arms, dust, sparkles, bloom, drag tilt, click supernova & full color/arms/twist editor drawer) |
| `web/rose_3d.html` | ~440 | Bloom — Rosa 3D | Zero-dep 3D Z-buffer Canvas + 1/4-res bloom port of `python/rose_3d.py` |
| `web/cyber_page.html` | ~1,300 | Cyber Page — Dedicatoria Interactiva | Always-visible dedication over movie-grade Matrix rain, 4-tab top-right `Editar` studio (themes, fonts, frames, custom-word rain), 4-format HD PNG export & standalone share page |
| `web/corazon_mariposas.html` | 1,038 | Corazón de Mariposas — Morpho Azul & Plata | Zero-dep Canvas 2D |
| `web/sunflower.html` | 998 | Sunflower — Bloom | Zero-dep Canvas 2D |
| `web/gatito.html` | 995 | Gatito Navideño — ASCII Lights | Zero-dep Canvas 2D |
| `web/peces_koi.html` | 912 | Golden Koi — The Endless Flow | Zero-dep Canvas 2D |
| `web/vela.html` | 724 | Vela — Incendio ASCII | Zero-dep Canvas 2D |
| `web/carta.html` | 670 | Carta — Sobre a Rosa ASCII | Zero-dep Canvas 2D |
| `web/corazon.html` | 601 | Love Heart — En Todos los Idiomas | Zero-dep Canvas 2D |
| `web/Flor.html` | ~510 | Flor Animada — Crecimiento Botánico | Redesigned multi-stage growing flower (Canvas 2D + `web/shared/scene-ui.js`) |
| `web/Para_Ti.html` | ~470 | Burbujas de Amor — Pulsa para Ti | Zero-dep Canvas 2D (`PULSAR` button, auto-cadence 34 love bubbles, heart bursts, Video/GIF/HTML exporter with `allowImages: false`) |
| `web/corazon_3d.html` | ~385 | Corazón 3D — Diamante & Partículas | Zero-dep 3D Canvas diamond heart + particles (replaces broken Skypack `3DKokoro`) |
| `web/aleatorio.html` | ~425 | Cielo de Mensajes — Nubes & Corazones | Zero-dep Canvas 2D (5 parallax clouds, 32 swaying hearts, 30 love bubbles, Video/GIF/HTML exporter with `allowImages: false`) |
| `web/kokoro.html` | 150 | Para ti ❤️ | Renamed from legacy Kokoro entry page (Zero-dep Canvas 2D) |

### Shared Web Dashboard (`web/shared/`)
- `web/shared/scene-ui.css` — Unified top bar (`← Galería` + multi-format `Descargar ▾` popover menu + pulsing video recording indicator) and bottom-right `.controls` / `.btn` dashboard styles themed via `--love-ui-*` CSS variables, with responsive mobile/tablet/landscape rules (fixed full-width download menu on `< 640px`, compact non-colliding top bar & safe-area insets).
- `web/shared/scene-ui.js` — `LoveSceneUI.mount()`, `LoveSceneUI.registerExporter()`, smart gallery back navigation, embedded portable viewer bridge (`data-embedded="true"` via `postMessage`), universal multi-format HD exporter (standalone `.html`, HD `.png`/`.jpg` 97%/`.webp` 96% via Canvas compositor or custom 2K renderer, looping HD `.gif` at 14–15 FPS via perceptual-weighted Median-Cut + 6-6-6 Redmean LUT + Bayer 4×4 dithering + chunked LZW encoder with area-based resolution up to `440k px`, and exact-duration 30 FPS `.mp4`/`.webm` video recording prioritizing H.264 High Profile `avc1.6400xx` at 10–16 Mbps Full HD desktop / 6–9.5 Mbps mobile HD using a non-occluded DOM-mounted canvas, `onstart`-synced `captureStream(0)`/`requestFrame()`, `recorder.start()` without `timeslice`, pure-JS fMP4→flat faststart MP4 remuxer, encoder tail flush, and pure-JS WebM EBML `Duration` patching), and `LoveMath` helpers shared across all 18 `web/*.html` scenes.

### Frontend Sub-App (`apps/cyber-page/`)
- `apps/cyber-page/package.json` — React 19 + TypeScript 5.9 + Vite 7 + Tailwind CSS 3 + Radix UI + Framer Motion (`src/pages/Home.tsx`, `src/sections/BirthdayCard.tsx`, `src/sections/CyberRain.tsx`, 53 UI primitives in `src/components/ui/`).

### Artifacts & Tooling Directories
- `README.md` — Root documentation covering gallery preview, scene catalog, Python commands, MP4 export, and AIEF checks.
- `favicon.svg`, `favicon.ico`, `apple-touch-icon.png` — Official Love brand emblem (symmetrical ruby-rose heart + golden 4-point star core + celestial orbit on obsidian-wine badge), displayed in `index.html` header, auto-injected into all `web/*.html` scenes by `web/shared/scene-ui.js`, inlined into `love_offline.html` by `scripts/build_portable.py`, and applied as PyQt6 window icon in `python/love_core.py`.
- `pyrightconfig.json` — Configures portable `extraPaths: ["python"]` for Pyright/Pylance so `python/sunflower.py` resolves `from bloom import ...` cleanly without overriding `--system-site-packages`.
- `.gitignore` — Excludes `.venv/`, `__pycache__/`, `*.mp4` (`rosa.mp4`), `node_modules/`, `dist/`, logs, IDE files.
- `rosa.mp4` (`~158.7 MB`, gitignored) — Local MP4 render from `python/rose_3d.py`.
- `.venv/` (gitignored) — Local Python 3.14 virtual environment.
- `scripts/aief.py` — Zero-dependency AIEF L3 validator (`doctor` & `validate refs`).
- `scripts/build_portable.py` — Zero-dependency Python builder that packages `index.html`, all 19 `web/*.html` scenes, and deduplicated `web/shared/scene-ui.{css,js}` into a single portable `love_offline.html` for mobile/offline use (with `postMessage` bridge for scene downloads, binary `Blob` `.mp4`/`.webm`/`.gif` downloads, HD image exports, and dedicated HTML shares).
- `love_offline.html` — Generated single-file offline gallery ready to copy directly onto Android/iOS phones without a server.
- `AGENTS.md`, `context/`, `workflow/`, `docs/standards/`, `.ai-adapters/`, `.cursor/`, `.github/` — AIEF L3 engineering memory & workflow scaffolding.

## Verified Commands
- Run a scene: `.venv/bin/python python/<scene>.py`
- Export 3D rose video: `.venv/bin/python python/rose_3d.py --save rosa.mp4 --duration 12 --size 1080x1920 --headless`
- Headless snapshot: `QT_QPA_PLATFORM=offscreen LOVE_SNAPSHOT=4.0:/tmp/snap.png .venv/bin/python python/carta.py`
- Serve gallery locally: `python3 -m http.server 8000` (open `http://localhost:8000/`)
- Build single-file offline bundle: `.venv/bin/python scripts/build_portable.py` (outputs `love_offline.html`)
- Run Cyber Page app: `cd apps/cyber-page && npm install && npm run dev`
- Syntax check: `.venv/bin/python -m py_compile python/*.py scripts/*.py`
- AIEF checks: `.venv/bin/python scripts/aief.py doctor` and `.venv/bin/python scripts/aief.py validate refs`
