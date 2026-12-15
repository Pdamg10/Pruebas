# Report: Multi-Page Themed Gallery, Neo Galaxia Dual-Mode & 3 New Dual-Target Scenes

- **Date:** 2026-12-14
- **Scope:** Root multi-page category gallery architecture (`index.html` + 4 themed category pages + `web/shared/gallery-*`), `neo_galaxia` Mode 2 (Cenital + orbital rings), and 3 new Python ↔ Web scenes (`lilium_orientalis`, `sakura_3d`, `snowman_code`), expanding Love from 19 to **22 dual-target scenes**.

## Key Changes
1. **Neo Galaxia Dual-Mode (`web/neo_galaxia.html`, `python/neo_galaxia.py`):**
   - Preserved the original tilted 3D galaxy as **Mode 1 (`Espiral 3D`)**.
   - Added **Mode 2 (`Neon Cenital`, shortcut `V`)**: top-down perspective (`squash = 1.0`, `tilt = 0.0`), 3 thin translucent concentric orbital rings, purple/magenta nebulous spiral arms with golden-cyan core clusters, and tracked `NEON GALAXY` header (toggleable in the web `Editar` drawer).
2. **Data-Driven Multi-Page Category Gallery (`index.html`, `botanica.html`, `corazones.html`, `cosmos.html`, `ascii.html`, `web/shared/gallery-{data,ui}.js`, `web/shared/gallery-ui.css`, `web/shared/scene-ui.js`):**
   - Consolidated all scene metadata into a single source of truth (`web/shared/gallery-data.js`).
   - Turned `index.html` into a clean 2×2 Collection Hub and created 4 dedicated themed pages (`botanica.html` 8 scenes, `corazones.html` 7 scenes, `cosmos.html` 3 scenes, `ascii.html` 4 scenes), each with bespoke CSS tokens and a category-matched ambient `<canvas>` animation.
   - Upgraded `web/shared/scene-ui.js` with `SCENE_CATEGORY_MAP` so every scene's top-left back button automatically returns to its owning category page (`← Botánica`, `← Corazones`, `← Cosmos & Código`, `← ASCII`).
3. **Three New 1:1 Dual-Target Scenes (`python/` ↔ `web/`):**
   - **`lilium_orientalis`** (`python/lilium_orientalis.py`, `web/lilium_orientalis.html`): 3D parametric bouquet of 3 lilies + top bud transitioning from wireframe stems/petals to radial luminous fill with freckles & 6 arched stamens; unifies both *Amatista* (`Lilium Orientalis`) and *Stargazer Rosa & Esmeralda* presets plus 4 extra palettes.
   - **`sakura_3d`** (`python/sakura_3d.py`, `web/sakura_3d.html`): 3D fractal sakura tree in 4 choreographed/clickable phases (`01 Skeleton` emerald glow → `02 Bark` & zen rocks → `03 Blossoms` canopy → `04 Petals` 3D rain) with 6 seasonal palettes.
   - **`snowman_code`** (`python/snowman_code.py`, `web/snowman_code.html`, `web/assets/snowman_original.mp3`): Tilted macro-lens Python code cinema keeping the Snowman code poem as the sole reference locked phrase-by-phrase to the hardware audio clock of the original **Sia — Snowman** chorus clip (`15 s` exact verse default, extendable up to `30 s`), Day→Night snow cut at `8.18 s`, custom lyrics/code editor, custom song replacement (`O` on desktop / file picker on web) with automatic `15–30 s` trimming + interactive waveform, and audio-muxed video export via `web/shared/scene-ui.js`.

## Verification
- `.venv/bin/python -m py_compile python/*.py scripts/*.py` passed cleanly.
- `node --check` passed on all shared JS files and extracted inline scripts from all 4 touched/created HTML scenes.
- Headless PyQt6 snapshots (`QT_QPA_PLATFORM=offscreen`) were rendered and visually inspected for `neo_galaxia` (Cenital), `lilium_orientalis` (Amatista & Stargazer), `sakura_3d` (Skeleton & Petals), and `snowman_code` (Day & Night), catching and fixing a Z-depth sign inversion in `lilium_orientalis` and refining canopy spread/petal scale in `sakura_3d`.
