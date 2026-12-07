# Proposal Phase — Love

Use this phase for new visual scenes, rendering engine extensions (`python/bloom.py`, `python/rose_3d.py`), gallery updates, or multi-file refactors. Skip for small, clearly scoped tweaks (see `docs/standards/patterns/phase-router.md`).

## Checklist
1. **Goal & Visual Intent:** Describe the scene, effect, or fix clearly and define what "done" looks like (visual state, interactivity, FPS target, or video export spec).
2. **Context Pre-Load:** Consult `context/business/domain-model.md`, `context/tech/architecture.md`, and `context/experience/INDEX.md` before proposing changes.
3. **Affected Targets:** Identify which pieces are touched:
   - `python/bloom.py` (shared botanical engine)
   - Desktop Python scenes (`python/sunflower.py`, `python/carta.py`, `python/corazon.py`, `python/corazon_mariposas.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`, `python/kokoro.py`)
   - 3D / Video export (`python/rose_3d.py`)
   - Root gallery (`index.html`) and standalone HTML5/Three.js scenes (`web/*.html`)
   - React/Vite mini-app (`apps/cyber-page/`)
4. **Parity & Invariants Check:** Explicitly decide whether both `python/` and `web/` targets should be updated, and verify no regressions to OpenCV/PyQt6 Qt plugin safety, `QImage` buffer ownership, or headless snapshot hooks.
