# Review Phase — Love

Final verification gate before finishing a task.

## Acceptance Checklist
- [ ] **Syntax & imports clean:** `.venv/bin/python -m py_compile python/*.py scripts/*.py` succeeds with zero errors.
- [ ] **Visual / headless check:** Modified Python scenes render cleanly under `QT_QPA_PLATFORM=offscreen` (`LOVE_SNAPSHOT`, `BLOOM_EXPORT_FRAMES`, or `--headless`); `index.html` links resolve to existing `web/*.html` files.
- [ ] **Invariants preserved:**
  - `python/rose_3d.py` (and any `cv2` + `PyQt6` script) saves/restores `QT_QPA_PLATFORM_PLUGIN_PATH`.
  - No dangling `QImage` buffers or unvectorized per-pixel Python loops added to frame ticks.
  - Controls (`Space`, `R`, `Esc`, mouse/click) work as documented.
  - Large media (`*.mp4`), `.venv/`, and `node_modules/` stay excluded by `.gitignore`.
- [ ] **Memory synchronized:** `context/` reflects all scene, command, dependency, or lesson changes, and both `.venv/bin/python scripts/aief.py validate refs` and `.venv/bin/python scripts/aief.py doctor` pass with 0 errors.
