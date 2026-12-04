#!/usr/bin/env python3
"""
Zero-dependency hygiene checker for overwrite-only HANDOFF.md files.
Enforces Clean-Room Token Discipline (Rule Pack 033):
  1. File exists and is non-empty.
  2. Total non-blank lines <= 20 (prevents context bloat).
  3. Total characters <= 2,400.
  4. Rejects pasted chat transcripts / stack traces / raw JSONL dumps.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_NON_EMPTY_LINES = 20
MAX_CHARS = 2400
BANNED_PATTERNS = [
    (r"^\s*\{.*\"step_index\"", "Looks like a raw JSONL transcript dump"),
    (r"Traceback \(most recent call last\):", "Contains a raw Python stack trace (redirect to a log file)"),
    (r"^(User|Assistant|Human|AI):\s", "Contains pasted chat dialogue turns"),
]


def check_handoff(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"File not found: {path}"]

    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return [f"File is empty: {path}"]

    non_empty = [ln for ln in text.splitlines() if ln.strip()]
    if len(non_empty) > MAX_NON_EMPTY_LINES:
        errors.append(
            f"Too many non-empty lines: {len(non_empty)} (limit <= {MAX_NON_EMPTY_LINES}). "
            "Overwrite stale history instead of appending."
        )

    if len(text) > MAX_CHARS:
        errors.append(f"Too long: {len(text)} chars (limit <= {MAX_CHARS}).")

    for idx, ln in enumerate(text.splitlines(), start=1):
        for pat, reason in BANNED_PATTERNS:
            if re.search(pat, ln):
                errors.append(f"Line {idx}: {reason}")

    return errors


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("HANDOFF.md")
    errs = check_handoff(target)
    if errs:
        print(f"FAIL [{target.name}] ({len(errs)} issue(s)):")
        for e in errs:
            print(f"  - {e}")
        return 1
    non_empty = sum(1 for ln in target.read_text(encoding="utf-8").splitlines() if ln.strip())
    print(f"PASS [{target.name}] ({non_empty}/{MAX_NON_EMPTY_LINES} non-empty lines, clean-room ready)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
