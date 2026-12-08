# Love — AI Engineering Guide (AIEF L3)

This is the repository-level entry point for AI-assisted engineering on **Love** (unified with `Pdamg10/Pruebas`) — a multi-target creative coding & procedural visual art collection (PyQt6 / NumPy / Pillow / OpenCV / Matplotlib desktop scenes & video export + zero-dependency HTML5 Canvas web gallery + React/Vite `apps/cyber-page`).

## Language & Communication
- Communicate with the user in **Spanish** by default.
- Keep code, CLI commands, types, filenames for new technical utilities, and technical identifiers clear and consistent (preserve existing scene filenames under `python/` and `web/`).

## Project Overview
- **One-liner:** Interactive procedural animations, romantic/botanical visual scenes, 3D parametric rose exporter, and a React/Vite mini-app organized cleanly into `python/`, `web/`, `index.html`, and `apps/cyber-page/`.
- **Core targets:**
  - **Desktop Interactive (`python/`):** Shared core (`python/love_core.py`), 60 FPS PyQt6 widgets (`python/bloom.py` + `python/sunflower.py`, `python/lirio_arana.py`, `python/loto.py`, `python/neo_galaxia.py`, `python/corazon_3d.py`, `python/flor.py`, `python/cyber_page.py`, `python/para_ti.py`, `python/aleatorio.py`, `python/carta.py`, `python/corazon.py`, `python/corazon_mariposas.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`), OpenCV 3D particle renderer / MP4 exporter (`python/rose_3d.py`), and Matplotlib animation (`python/kokoro.py`) — full 17/17 1:1 parity with `web/`.
  - **Web Gallery & Scenes (`index.html` + `web/`):** Root zero-dependency gallery (`index.html`) linking 17 interactive browser scenes (`web/*.html`) wired to the shared dashboard & math utilities (`web/shared/scene-ui.css`, `web/shared/scene-ui.js`).
  - **React/Vite Mini-App (`apps/cyber-page/`):** Standalone React 19 + TypeScript + Vite 7 + Tailwind + Radix UI app (`BirthdayCard`, `CyberRain`).

## Quick Commands
- **Run any Desktop scene:** `.venv/bin/python python/sunflower.py` (or `python/carta.py`, `python/corazon.py`, `python/corazon_mariposas.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`, `python/rose_3d.py`, `python/kokoro.py`)
- **Export 3D Rose MP4 (headless):** `.venv/bin/python python/rose_3d.py --save rosa.mp4 --duration 12 --size 1080x1920 --headless`
- **Headless Snapshot (PyQt6 scenes):** `QT_QPA_PLATFORM=offscreen LOVE_SNAPSHOT=4.0:/tmp/out.png .venv/bin/python python/carta.py`
- **Headless Bloom Frames:** `QT_QPA_PLATFORM=offscreen BLOOM_EXPORT_FRAMES=1 .venv/bin/python python/sunflower.py`
- **Preview Web Gallery locally:** `python3 -m http.server 8000` (open `http://localhost:8000/` for `index.html`)
- **Run Cyber Page app:** `cd apps/cyber-page && npm install && npm run dev`
- **Syntax Check (all Python modules):** `.venv/bin/python -m py_compile python/*.py scripts/*.py`
- **AIEF Health Check:** `.venv/bin/python scripts/aief.py doctor`
- **AIEF Ref Validation:** `.venv/bin/python scripts/aief.py validate refs`

## Engineering Invariants & Guardrails
1. **Dual-target parity (`python/` ↔ `web/`):** All 17 scenes (`lirio_arana`, `loto`, `neo_galaxia`, `rose_3d`, `cyber_page`, `sunflower`, `corazon_mariposas`, `corazon`, `carta`, `peces_koi`, `gatito`, `vela`, `kokoro`, `corazon_3d`, `flor`/`Flor`, `para_ti`/`Para_Ti`, `aleatorio`) have 1:1 `.py` and `.html` counterparts and should preserve visual choreography and controls (`Space` pause/resume, `R` restart, `Click`/drag interactive effect, `Esc` exit on desktop). All `web/*.html` scenes and `index.html` should remain self-contained with zero external JS CDN dependencies (avoid dead CDNs like `skypack.dev`).
2. **OpenCV + PyQt6 Qt plugin safety & shared modules:** Import `cv2` via `import_cv2_safe()` from `python/love_core.py` (which saves/restores `QT_QPA_PLATFORM_PLUGIN_PATH`), reuse math/easing & `run_scene_app()` from `python/love_core.py` in desktop scenes, and reuse `web/shared/scene-ui.css` + `web/shared/scene-ui.js` for the navigation/controls dashboard in web scenes.
3. **NumPy vectorization & 60 FPS budget:** Keep per-frame rendering inside the ~16 ms frame budget. Heavy grids, fire fBm fields, ASCII glow fields, and 3D particle projections must remain vectorized in NumPy or downscaled (e.g., 1/4-res Gaussian bloom) rather than Python pixel loops.
4. **Headless visual verification hooks:** Preserve `LOVE_SNAPSHOT=<seconds>:<output.png>` in PyQt6 scenes, `BLOOM_EXPORT_FRAMES` in `python/bloom.py`, and `--headless` in `python/rose_3d.py` so frames can be rendered and inspected without a display server (`QT_QPA_PLATFORM=offscreen`).
5. **QImage buffer ownership:** Whenever constructing a `QImage` from raw bytes or a NumPy array (`bytes`, `bgr.data`), either keep the backing buffer alive for the entire paint lifecycle or call `.copy()` before returning the image.
6. **Git & large media hygiene:** Keep `.venv/`, `__pycache__/`, `node_modules/`, `dist/`, and rendered videos (`*.mp4`, including `rosa.mp4` ~151 MB which exceeds GitHub's 100 MB limit) in `.gitignore`. Remote `origin` points to `https://github.com/Pdamg10/Pruebas.git` (`main`).
7. **Mandatory Post-Change Memory Sync (NON-NEGOTIABLE):** After completing **every** code, scene, architecture, config, or workflow change, you MUST update the project memory under `context/` before finishing the task:
   - Update `context/PROJECT_PROFILE.yaml`, `context/tech/architecture.md`, `context/tech/REPO_SNAPSHOT.md`, and/or `context/business/domain-model.md` whenever scenes, dependencies, controls, rendering pipelines, or commands change.
   - Add or update a lesson in `context/experience/lessons/` and index it in `context/experience/INDEX.md` whenever a bug, pitfall, invariant, or durable pattern is discovered or changed.
   - Record significant milestones or new scenes in `context/experience/reports/` and index it in `context/experience/INDEX.md`.
   - Run `.venv/bin/python scripts/aief.py validate refs` and `.venv/bin/python scripts/aief.py doctor` after updating memory files to guarantee zero broken references.

## Auto-Behavior (AIEF L3)
- **Phase Routing:** Follow `docs/standards/patterns/phase-router.md` and `workflow/INDEX.md` (`proposal → design → implement → review`, applying skip conditions for small/non-architectural changes).
- **Selective Context Loading:** Follow `docs/standards/patterns/context-loading.md`:
  - Scenes catalog / gallery / controls / visual parity / outputs → `context/business/domain-model.md`
  - Rendering pipelines / `python/bloom.py` / PyQt6 / OpenCV / HTML5 Canvas / `apps/cyber-page` → `context/tech/architecture.md` & `context/tech/REPO_SNAPSHOT.md`
  - Any non-trivial implementation or bug fix → search `context/experience/INDEX.md` first.
- **Compounding Experience:** Follow `docs/standards/patterns/experience-mgmt.md` — always keep `context/` synchronized after every change so memory never drifts from the codebase.

## Context & Workflow Entries
- Context Index: `context/INDEX.md`
- Project Profile: `context/PROJECT_PROFILE.yaml`
- Workflow Index: `workflow/INDEX.md`
- Standards & Patterns: `docs/standards/patterns/phase-router.md`, `docs/standards/patterns/context-loading.md`, `docs/standards/patterns/experience-mgmt.md`
- Tool Adapters: `.ai-adapters/README.md`
