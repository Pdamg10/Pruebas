# Implement Phase — Love

Execute the scoped changes cleanly while honoring all guardrails in `AGENTS.md`.

## Execution Steps
1. **Implement cleanly:** Keep math helpers readable, constants grouped at top-level, and preserve standalone executability of each scene under `python/` and `web/`.
2. **Maintain target parity:** If updating a paired scene (`python/*.py` + `web/*.html`), apply matching visual/control updates to both unless explicitly scoped to a single target, and keep `index.html` updated when adding or renaming web scenes.
3. **Verify syntax & runtime:**
   - Python compilation: `.venv/bin/python -m py_compile python/*.py scripts/*.py`
   - Headless frame verification: render at least one snapshot via `QT_QPA_PLATFORM=offscreen LOVE_SNAPSHOT=<t>:/tmp/check.png .venv/bin/python python/<scene>.py` (or `BLOOM_EXPORT_FRAMES=1` / `python/rose_3d.py --headless`) when modifying visual output.
4. **Mandatory Post-Change Memory Sync:** Update affected files under `context/` (`context/PROJECT_PROFILE.yaml`, `context/tech/architecture.md`, `context/tech/REPO_SNAPSHOT.md`, `context/business/domain-model.md`, `context/experience/lessons/` + `context/experience/INDEX.md`, `context/experience/reports/`) and run `.venv/bin/python scripts/aief.py validate refs` and `.venv/bin/python scripts/aief.py doctor`.
