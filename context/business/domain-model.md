# Domain Model — Love

**Love** (merged with `Pdamg10/Pruebas`) is a unified gallery of interactive generative art, botanical/ASCII visual scenes, 3D particle animations, and a React/Vite mini-app, organized cleanly across `python/`, `web/`, `index.html`, and `apps/cyber-page/`.

## Scene Catalog & Dual-Target Parity

| Scene | Desktop (`python/`) | Web (`web/`) | Core Visual Theme | Key Interactive Controls |
|-------|---------------------|--------------|-------------------|--------------------------|
| **Sunflower** | `python/sunflower.py` + `python/bloom.py` | `web/sunflower.html` | Procedural botanical sunflower (golden angle `137.5°`, curved stem, 2 leaf pairs, 34 petals, 1,400 phyllotaxis seeds, optical glow) | `Click` / `R` restart · `Space` pause · `Esc` exit |
| **Carta** | `python/carta.py` | `web/carta.html` | ASCII envelope with heart seal opening and blooming into a red rose | `Click` ASCII sparks · `Space` pause · `R` replay · `Esc` exit |
| **Corazón (64 idiomas)** | `python/corazon.py` | `web/corazon.html` | Parametric heart filled with "I love you" in 64 languages using collision-checked word packing & anti-repetition balancing | `Click` red sparks · `Space` pause · `R` replay · `Esc` exit |
| **Corazón de Mariposas** | `python/corazon_mariposas.py` | `web/corazon_mariposas.html` | Blue Morpho butterflies flying in from all 4 edges to assemble a glowing heart with blue/silver `✦` sparkles | `Click` flutter + sparkles · `Z` / `Wheel` 2× wing venation zoom · `G` toggle glow · `Space` pause · `R` replay · `Esc` exit |
| **Gatito Navideño** | `python/gatito.py` | `web/gatito.html` | Christmas ASCII kitten with full-background snowfall | `Mouse move` eyes & head follow cursor · `Click` floating pink hearts · `Space` pause · `R` replay · `Esc` exit |
| **Peces Koi** | `python/peces_koi.py` | `web/peces_koi.html` | ASCII Golden Koi growing from babies into Yin-Yang adults | `Click` pond ripples + light crumbs accelerating growth · `G` toggle underwater glow · `Space` pause · `R` reset to babies · `Esc` exit |
| **Vela** | `python/vela.py` | `web/vela.html` | ASCII match lighting a trembling candle that falls and sparks a vectorized turbulent ASCII fire | `Mouse move` breeze tilting flame/fire · `Click` extra sparks/embers · `Space` pause · `R` replay from match · `Esc` exit |
| **Kokoro (Para ti)** | `python/kokoro.py` | `web/kokoro.html` | Parametric heart of 45 arc-length-spaced pulsing `"I Love You"` nodes (`Matplotlib` desktop / `Canvas 2D` web) | Continuous loop (`Matplotlib` window / responsive browser canvas) |
| **Rosa 3D** | `python/rose_3d.py` | `web/rose_3d.html` | 3D Paul Nylander parametric rose (petals, curved stem + calyx, 2 veined leaves, green comet helix) + 1/4-res Gaussian bloom (`NumPy/OpenCV` desktop / `O(N)` Z-buffer Canvas web) | Drag orbit (web) · `Space` pause · `R` restart · `G` glow · `Esc` exit (desktop) · CLI `--save`, `--duration`, `--size`, `--headless` |
| **Cyber Page** | *(React/Vite source in `apps/cyber-page/`)* | `web/cyber_page.html` | Movie-grade Matrix digital rain (staggered columns, glowing white leading glyph, phosphor fading trails, live glyph shimmer, katakana/Spanish/binary/romantic/custom-word charsets) + always-visible customizable dedication card | Top-right `Editar` 4-tab studio (`Texto`, `Tarjeta`, `Lluvia`, `Compartir`): 6 one-click themes, 5 card styles, 4 fonts, alignment, sizes, icons, opacity/glow/radius, independent or synced colors · 4 HD PNG formats (`4:5`, `9:16`, `1:1`, `16:9`) & native share · Dedicated standalone page (`?data=...&view=1` or `.html`) |
| **Corazón 3D** | *(Web only)* | `web/corazon_3d.html` | Zero-dependency 3D faceted diamond heart with Phong flat-shading, 3D heart-contour particles, starfield & floating hearts (replaces broken Skypack Three.js `3DKokoro`) | Drag orbit · `Space` pause · `R` reset angle |
| **Flor Animada** | *(Web only)* | `web/Flor.html` | Multi-stage growing botanical flower on Canvas 2D (seed → curved stem → 4 veined leaves → calyx/bud → 3 layered petal rings → golden stamens, pollen & animated butterflies) | `Click` pollen burst · `Space` pause · `R` replant |
| **Para Ti** | *(Web only)* | `web/Para_Ti.html` | Romantic interactive web greeting scene | Browser scene |
| **Animación de Amor** | *(Web only)* | `web/aleatorio.html` | Randomized romantic animation scene | Browser scene |

## Gallery & Sub-Apps
- **Web Gallery (`index.html`) & Shared Dashboard (`web/shared/scene-ui.css`, `web/shared/scene-ui.js`):** Zero-dependency root landing page with category filtering (`Todas (14)`, `Corazones`, `Botánica`, `ASCII & Escenas`) linking all 14 `web/*.html` scenes; every scene reuses the shared top bar (`← Galería` + multi-format `Descargar ▾` menu supporting standalone `.html`, HD `.png`/`.jpg`/`.webp`, and live 30 FPS `.mp4`/`.webm` video recording on Canvas scenes via `MediaRecorder`), floating `.controls` dashboard, and `LoveMath` helpers.
- **Cyber Page (`web/cyber_page.html` + `apps/cyber-page/`):** Standalone zero-dependency browser version at `web/cyber_page.html` plus full React 19 + Vite 7 + Tailwind + shadcn/ui source in `apps/cyber-page/` (`BirthdayCard.tsx`, `CyberRain.tsx`).

## Shared Interaction & Experience Rules
1. **Standardized Controls Contract:** Core PyQt6 & Canvas scenes support `Space` (pause/resume) and `R` (restart animation); PyQt6 scenes also bind `Esc` to exit.
2. **Self-Contained Web Portability & Navigation State:** `index.html` (with crimson velvet mesh background and `sessionStorage` scroll + filter restoration on both `← Galería` and browser Back) and core Canvas scenes in `web/` have zero external JS dependencies; legacy scenes (`web/Para_Ti.html`, `web/aleatorio.html`) only reference optional Google Fonts.
3. **Deterministic Visual Verification:** Core PyQt6 desktop scenes expose headless render hooks (`LOVE_SNAPSHOT=<t>:<path.png>`, `BLOOM_EXPORT_FRAMES`, or `python/rose_3d.py --headless`).
4. **Generated Media Artifacts:** Video exports such as `rosa.mp4` (`~151 MB`) are ignored by Git (exceeds GitHub's 100 MB file limit) and regenerated via `python/rose_3d.py`.
