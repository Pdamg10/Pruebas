#!/usr/bin/env python3
"""Zero-dependency AIEF L3 health checker and reference validator for Love.

Usage:
    .venv/bin/python scripts/aief.py doctor
    .venv/bin/python scripts/aief.py validate refs
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "AGENTS.md",
    "context/INDEX.md",
    "context/PROJECT_PROFILE.yaml",
    "context/business/domain-model.md",
    "context/tech/REPO_SNAPSHOT.md",
    "context/tech/architecture.md",
    "context/experience/INDEX.md",
    "workflow/INDEX.md",
    "workflow/phases/proposal.md",
    "workflow/phases/design.md",
    "workflow/phases/implement.md",
    "workflow/phases/review.md",
    "docs/standards/patterns/phase-router.md",
    "docs/standards/patterns/context-loading.md",
    "docs/standards/patterns/experience-mgmt.md",
    "docs/standards/skill-spec.md",
    "docs/standards/command-spec.md",
    "docs/standards/agent-spec.md",
    ".ai-adapters/README.md",
    ".cursor/rules/aief.mdc",
    ".github/copilot-instructions.md",
    "scripts/aief.py",
]

SCAN_TARGETS = [
    "AGENTS.md",
    "context",
    "workflow",
    "docs/standards",
    ".ai-adapters",
    ".cursor",
    ".github",
]

VALID_EXTS = (".md", ".yaml", ".yml", ".py", ".html", ".mdc", ".json", ".mp4")

# Match inline backtick paths or markdown link targets / table cells
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
TABLE_PATH_RE = re.compile(r"\|\s*((?:lessons|reports)/[A-Za-z0-9_./-]+\.md)\s*\|")

TEMPLATE_TOKENS = ("{", "}", "*", "<", ">", "YYYY-MM", "://", " ")


def _iter_aief_docs() -> list[Path]:
    files: list[Path] = []
    for target in SCAN_TARGETS:
        p = ROOT / target
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix in (".md", ".mdc"):
                    files.append(child)
    return files


def _strip_fenced_blocks(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def _is_candidate_path(raw: str) -> bool:
    s = raw.strip().rstrip(".,;:")
    if not s or s.startswith(("/", "-", "#", ".")):
        # Allow relative dotfiles like .ai-adapters/README.md or .cursor/rules/aief.mdc
        if not s.startswith((".ai-adapters/", ".cursor/", ".github/")):
            return False
    if any(tok in s for tok in TEMPLATE_TOKENS):
        return False
    if s.endswith("/"):
        return s.startswith(("context/", "workflow/", "docs/", ".ai-adapters/", ".cursor/", ".github/"))
    return s.endswith(VALID_EXTS)


def _resolve_ref(source_file: Path, ref: str) -> bool:
    clean = ref.strip().rstrip(".,;:")
    if (ROOT / clean).exists():
        return True
    if (source_file.parent / clean).exists():
        return True
    return False


def cmd_validate_refs() -> int:
    docs = _iter_aief_docs()
    checked = 0
    broken: list[tuple[str, str]] = []

    for doc in docs:
        content = _strip_fenced_blocks(doc.read_text(encoding="utf-8"))
        refs: set[str] = set()
        for m in BACKTICK_RE.finditer(content):
            val = m.group(1).strip()
            if _is_candidate_path(val):
                refs.add(val)
        for m in MD_LINK_RE.finditer(content):
            val = m.group(1).split("#", 1)[0].strip()
            if _is_candidate_path(val):
                refs.add(val)
        for m in TABLE_PATH_RE.finditer(content):
            val = m.group(1).strip()
            if _is_candidate_path(val):
                refs.add(val)

        rel_doc = str(doc.relative_to(ROOT))
        for ref in sorted(refs):
            checked += 1
            if not _resolve_ref(doc, ref):
                broken.append((rel_doc, ref))

    if broken:
        print(f"[FAIL] {len(broken)} broken AIEF reference(s) out of {checked} checked:")
        for rel_doc, ref in broken:
            print(f"  - {rel_doc} -> {ref}")
        return 1

    print(f"[OK] AIEF reference validation passed ({checked} references across {len(docs)} docs, 0 broken).")
    return 0


def cmd_doctor() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Required AIEF L3 files
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.exists():
            errors.append(f"Missing required AIEF file: {rel}")
        elif p.stat().st_size == 0:
            errors.append(f"Empty required AIEF file: {rel}")

    # 2. Experience lessons & reports must be indexed in context/experience/INDEX.md
    exp_index_path = ROOT / "context/experience/INDEX.md"
    if exp_index_path.exists():
        exp_index = exp_index_path.read_text(encoding="utf-8")
        for sub in ("lessons", "reports"):
            sub_dir = ROOT / "context/experience" / sub
            if sub_dir.is_dir():
                for md in sorted(sub_dir.glob("*.md")):
                    expected = f"{sub}/{md.name}"
                    if expected not in exp_index:
                        errors.append(f"Unindexed experience file: context/experience/{expected}")

    # 3. Organized Python/HTML scenes & gallery should be documented in context/tech/REPO_SNAPSHOT.md
    snapshot_path = ROOT / "context/tech/REPO_SNAPSHOT.md"
    if snapshot_path.exists():
        snapshot = snapshot_path.read_text(encoding="utf-8")
        for subdir, pattern in (("python", "*.py"), ("web", "*.html")):
            target_dir = ROOT / subdir
            if target_dir.is_dir():
                for scene_file in sorted(target_dir.glob(pattern)):
                    rel_path = f"{subdir}/{scene_file.name}"
                    if rel_path not in snapshot and scene_file.name not in snapshot:
                        warnings.append(f"Scene file not listed in context/tech/REPO_SNAPSHOT.md: {rel_path}")
        for extra in ("index.html", "apps/cyber-page/package.json"):
            if (ROOT / extra).exists() and extra not in snapshot:
                warnings.append(f"Project entry not listed in context/tech/REPO_SNAPSHOT.md: {extra}")

    # 4. Run reference validation as part of doctor
    refs_rc = cmd_validate_refs()

    if warnings:
        print(f"[WARN] {len(warnings)} warning(s):")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print(f"[FAIL] AIEF doctor found {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    if refs_rc != 0:
        return refs_rc

    print(f"[OK] AIEF L3 doctor passed ({len(REQUIRED_FILES)} core files verified, 0 errors, {len(warnings)} warnings).")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "doctor":
        return cmd_doctor()
    if len(argv) >= 3 and argv[1] == "validate" and argv[2] == "refs":
        return cmd_validate_refs()

    print("Usage:\n  python scripts/aief.py doctor\n  python scripts/aief.py validate refs")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
