#!/usr/bin/env python3
"""
Zero-dependency hygiene checker for multi-agent message logs (Rule Pack 034).
Detects quota-burning filler pings ("Got it", "Still running", "No need to reply")
that wake up a coordinator chat without delivering a Done / Blocked / Failed state.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CHATTER_PATTERNS = [
    (r"\b(got it|acknowledged|roger that|copy that)\b", "Polite acknowledgment ping"),
    (r"\b(still running|currently running|working on it|in progress|task started|starting now)\b", "Non-terminal progress ping"),
    (r"\b(no need to reply|don't reply|no reply needed)\b", "Double-bill 'no need to reply' trap"),
]

ACTIONABLE_KEYWORDS = re.compile(
    r"\b(pass|fail|failed|blocked|error|completed|done|url|http|file://|\.md|\.py|\.json|\.mp4)\b",
    re.IGNORECASE,
)


def is_filler_ping(message: str) -> str | None:
    stripped = message.strip()
    if not stripped:
        return "Empty wakeup message"
    # Short messages matching polite/progress chatter without actionable output or error details
    if len(stripped) <= 180 and not ACTIONABLE_KEYWORDS.search(stripped):
        for pat, label in CHATTER_PATTERNS:
            if re.search(pat, stripped, re.IGNORECASE):
                return label
    # Always flag explicit "no need to reply" bounce traps when short
    if len(stripped) <= 140 and re.search(r"\b(no need to reply|no reply needed)\b", stripped, re.IGNORECASE):
        return "Double-bill 'no need to reply' trap"
    return None


def iter_messages(path: Path):
    for idx, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("{"):
            try:
                obj = json.loads(line)
                msg = str(obj.get("message") or obj.get("content") or obj.get("text") or "")
                yield idx, msg
                continue
            except json.JSONDecodeError:
                pass
        yield idx, line


def run_self_test() -> int:
    bad_samples = [
        "Got it! Starting now and will keep you posted.",
        "Task started, still running in the background...",
        "Thanks, no need to reply to this message.",
    ]
    good_samples = [
        "DONE: Verified 49/49 unit tests PASS; report saved to build-report.md.",
        "BLOCKED: Missing production API endpoint in config.json; please confirm target host.",
        "FAILED: Exit code 1 in schema check (missing required key 'status').",
    ]
    for s in bad_samples:
        assert is_filler_ping(s) is not None, f"Expected filler detection for: {s}"
    for s in good_samples:
        assert is_filler_ping(s) is None, f"Unexpected false positive for: {s}"
    print("PASS [check_worker_silence.py --self-test] (3/3 chatter traps caught, 3/3 valid 3-state reports passed)")
    return 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("Usage: python3 scripts/check_worker_silence.py [--self-test | <messages.jsonl|messages.txt>]")
        return 0
    if sys.argv[1] == "--self-test":
        return run_self_test()

    target = Path(sys.argv[1])
    if not target.is_file():
        print(f"FAIL: File not found: {target}")
        return 1

    violations = []
    total = 0
    for line_no, msg in iter_messages(target):
        total += 1
        reason = is_filler_ping(msg)
        if reason:
            snippet = msg.replace("\n", " ")[:72]
            violations.append(f"Line {line_no} [{reason}]: {snippet!r}")

    if violations:
        print(f"FAIL [{target.name}] ({len(violations)}/{total} messages violate 3-State Silence):")
        for v in violations[:15]:
            print(f"  - {v}")
        return 1

    print(f"PASS [{target.name}] ({total} messages checked, 0 polite/progress wakeup leaks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
