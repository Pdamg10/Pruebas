# AI Adapter Configurations — Love (AIEF L3)

Tool-specific entry points that connect AI assistants to the single source of truth in `AGENTS.md`.

## Active Adapters
- **Antigravity / Claude Code / Codex / OpenCode:** Native support via root `AGENTS.md`.
- **Cursor:** Active at `.cursor/rules/aief.mdc`.
- **GitHub Copilot:** Active at `.github/copilot-instructions.md`.

## Validation
Run `.venv/bin/python scripts/aief.py doctor` and `.venv/bin/python scripts/aief.py validate refs` after editing AIEF files to confirm all references remain consistent.
