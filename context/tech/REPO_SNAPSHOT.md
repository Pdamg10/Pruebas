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
- **Web & Frontend:** Root `README.md`, zero-dependency multi-page themed gallery (`index.html` Hub + `botanica.html`, `corazones.html`, `cosmos.html`, `ascii.html` backed by `web/shared/gallery-{data,ui}.js` & `gallery-ui.css`), 22 standalone scenes in `web/`, plus React 19 + Vite 7 + Tailwind source in `apps/cyber-page/`.

## Organized Source Inventory

### Python Modules (`python/`, 24 files — 2 shared libs + 22 scenes matching `web/` 1:1)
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
| `python/lilium_orientalis.py` | ~425 | `LiliumOrientalisWidget` (3D 3-lily bouquet + top bud, 4 stages wireframe → radial bloom with freckles/stamens, 6 presets including Amatista & Stargazer) | `PyQt6` |
| `python/sakura_3d.py` | ~385 | `Sakura3DWidget` (3D fractal sakura tree in 4 phases: Skeleton emerald → Bark & rocks → Blossoms canopy → Petals rain, 6 seasonal palettes) | `PyQt6` |
| `python/snowman_code.py` | ~680 | `SnowmanCodeWidget` (Poema en Código locked phrase-by-phrase to `QMediaPlayer` audio clock with `web/assets/snowman_original.mp3` default 15 s clip, Day→Night snow cut, `O` change song with `ffprobe` tag/sibling `.lrc` lyrics resolution & live trim-window slicing, `L` load `.lrc`/`.txt`, `M`/`[/]`/`,/.`/`T`) | `PyQt6`, `QtMultimedia` |
| `python/neo_galaxia.py` | ~410 | `NeoGalaxiaWidget` (dual-mode neon spiral galaxy: Mode 1 tilted 3D + Mode 2 `V` Cenital with orbital rings & `NEON GALAXY` header, 6 presets) | `PyQt6`, `numpy` |
| `python/aleatorio.py` | ~300 | `AleatorioWidget` (parallax clouds, floating hearts, 30 random love bubbles) | `PyQt6` |
| `python/kokoro.py` | 98 | `FuncAnimation` parametric heart `"I Love You"` | `numpy`, `matplotlib` |
| `python/sunflower.py` | 17 | Declarative script importing `scene`, `glow` from `bloom` | `numpy`, `bloom` |

### Web Gallery & HTML5 Scenes (`index.html` + 4 Category Pages + `web/`, 27 files)
| File | Lines | Title | Notes |
|------|-------|-------|-------|
| `index.html` + `{botanica,corazones,cosmos,ascii}.html` | ~28 each | Hub & 4 Categorías Temáticas | Data-driven zero-dep pages sharing `web/shared/gallery-data.js`, `gallery-ui.css`, `gallery-ui.js` (per-category palettes & ambient canvas animations, 22 scenes total) |
| `web/lilium_orientalis.html` | ~675 | Lilium Orientalis & Stargazer 3D | 3D parametric 3-lily bouquet + bud (wireframe → radial shader fill + freckles + 6 stamens), 6 presets (Amatista & Stargazer), HUD & `Editar` drawer |
| `web/sakura_3d.html` | ~615 | Code Sakura — Árbol de Cerezo 3D | 3D fractal sakura tree in 4 interactive phases (`Skeleton` → `Bark` → `Blossoms` → `Petals`), pre-rendered blossom sprites, phase bar & 6 seasonal palettes |
| `web/snowman_code.html` | ~2,350 | snowman.py — Poema en Código Cinemático | Tilted macro-lens code cinema locked phrase-by-phrase to Web Audio clock with `web/assets/snowman_original.m4a` (Sia - Snowman, 15 s default / 15–30 s), Day→Night snow cut, custom song upload with embedded ID3/MP4/FLAC/OGG tag reader + LRCLIB synced lyrics search + `.lrc`/`.txt` upload, draggable waveform trimmer with lyric markers slicing the exact chosen verse/chorus, Python/lyrics style toggle & fluid AAC-muxed MP4 export |
| `web/heart_star.html` | ~935 | Corazón de Estrellas — Constelación Luminosa | Classic 6×7 star-heart constellation (14/28 stars) with 6 cosmic palettes, `96×96` HD faceted star/flare/glow sprites, shooting stars, dual-scale optical bloom & responsive `Editar` drawer |
| `web/espiral_flor.html` | ~890 | Espiral de Flor — Geometría Luminosa Editable | 180-step Turtle spiral flower on 2× offscreen HD layer with 8 palettes (Rainbow, Ruby, Sapphire, Sakura, Amethyst, Sunset, Aurora, Cyber), Rainbow HSV / 3-tone gradient editor drawer, palette-matched radial backdrop, 96×96 star/bokeh/orbital/pen sparks & dual-scale optical bloom |
| `web/lirio_arana.html` | ~1,495 | Lirio de Araña — Higanbana 3D | 3-flower / 1-flower 3D luminous Spider Lily bouquet on cylindrical emerald fan stems anchored to bottom edge (12 curled ribbon petals + 10 fountain stamens per flower, misty moon, full-viewport stars/embers, 1/4+1/8-res bloom, 3D drag orbit & color editor drawer) |
| `web/loto.html` | ~595 | Loto Procedural — 137.5° en 3D | 34 golden-angle 3D lotus petals (`01 seed.place()` → `02 petals.open()` → `03 light.bloom()`), cyan orbital rings, wireframe + bloom, 3D drag orbit & full color/geometry editor drawer |
| `web/neo_galaxia.html` | ~1,120 | Neo Galaxia — Espiral 3D & Cenital | Dual-mode neon spiral galaxy (`3D` tilted original + `Cenital` mode with orbital rings & `NEON GALAXY` title, `V` toggle & full `Editar` drawer) |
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
- `web/shared/scene-ui.css` — Unified uncluttered top-corner pills (`← <Categoría>` + `✦ Menú`) and responsive Popup Studio Modal (centered modal on PC/tablet, bottom-sheet with safe-area padding on phone `<= 640px`) themed via `--love-ui-*`, housing `✨ Editar`, `🎮 Controles`, and `⬇ Descargar` inside one window.
- `web/shared/scene-ui.js` — `LoveSceneUI.mount()`, `LoveSceneUI.registerExporter()`, `LoveSceneUI.registerEditor()`, automatic DOM adoption of `#editorDrawer`/`.phase-bar`/`.controls` into the Popup Studio Modal, smart category-aware back navigation (`SCENE_CATEGORY_MAP`), embedded portable viewer bridge, universal multi-format HD exporter (HTML, PNG/JPG/WebP, GIF89a/LZW, fluid zero-copy 60/30 FPS CFR MP4 with 0.5 s interleaved AAC-LC audio muxing), and `LoveMath` helpers shared across all 22 `web/*.html` scenes.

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
