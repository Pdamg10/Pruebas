# Workflow Index — Love (AIEF L3)

Ordered engineering phase pipeline for non-trivial **Love** tasks. Follow `docs/standards/patterns/phase-router.md` to decide which phases to run or skip based on task scope.

## Pipeline
1. **Proposal** (`workflow/phases/proposal.md`) — Creative/technical goal, affected targets (`python/`, `web/`, `index.html`, `apps/cyber-page/`), parity decision, and acceptance criteria.
2. **Design** (`workflow/phases/design.md`) — Math/geometry model, rendering pipeline (NumPy vectorization, Pillow/OpenCV bloom, HTML5 Canvas 2D, React/Vite), controls contract, and 60 FPS budget.
3. **Implement** (`workflow/phases/implement.md`) — Scoped code changes, headless visual verification (`LOVE_SNAPSHOT` / `BLOOM_EXPORT_FRAMES` / `--headless`), syntax check, and mandatory post-change memory sync (`context/`).
4. **Review** (`workflow/phases/review.md`) — Visual & performance checklist, dual-target parity check, zero broken AIEF references, and workspace cleanliness.
