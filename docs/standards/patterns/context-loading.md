# Pattern: Context Loading

> Load only the context relevant to the current task — no more, no less.

## Loading Strategy

| Task Involves | Auto-load |
|---------------|-----------|
| Scenes, gallery (`index.html`), controls, visual parity, outputs | `context/business/domain-model.md` |
| Rendering pipelines, PyQt6, OpenCV, `python/bloom.py`, HTML5 Canvas, `apps/cyber-page`, FPS | `context/tech/architecture.md` & `context/tech/REPO_SNAPSHOT.md` |
| Any non-trivial implementation or debugging | `context/experience/INDEX.md` (search for matches) |

## How to Apply

Reference this pattern in your `AGENTS.md` under the auto-behavior section.
Specify which context files map to which task types.
