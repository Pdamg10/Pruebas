# Report: 2026-12 — Shared Core Extraction (`python/love_core.py` & `web/shared/`) + `web/Flor.html` Redesign

## Summary
Eliminated duplicated Python utilities and Web dashboard CSS/HTML across the repository while upgrading `web/Flor.html` into a true stage-by-stage growing botanical flower.

## What Changed
- **Shared Python Core (`python/love_core.py`):** Extracted `clamp`, `lerp`, `ease_out_cubic`, `ease_in_out_cubic`, `ease_out_back`, `smoothstep`, `parametric_heart_xy`, `point_in_polygon`, `import_cv2_safe()`, `center_window()`, and `run_scene_app()`. Refactored `python/bloom.py`, `python/carta.py`, `python/corazon.py`, `python/corazon_mariposas.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`, and `python/rose_3d.py` to import from `python/love_core.py`.
- **Shared Web Dashboard (`web/shared/scene-ui.css` + `web/shared/scene-ui.js`):** Extracted the unified `← Galería` link, bottom-right `.controls` / `.btn` glassmorphic dashboard (customizable via `--love-ui-*` CSS variables), `LoveSceneUI.mount()`, and `LoveMath`. Wired all 14 `web/*.html` scenes to the shared assets.
- **Botanical Growth Redesign (`web/Flor.html`):** Replaced the static tree/emoji-heart layout with a Canvas 2D multi-stage botanical animation (seed drop → curved S-stem → 4 veined leaves → calyx & bud → 3 layered petal rings → golden stamens, drifting pollen & animated butterflies).
