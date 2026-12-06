#!/usr/bin/env python3
"""
run_quiet_log.py — Zero-dependency Clean-Room Log Wrapper (Rule Pack 037).

Runs any command and enforces the 15-line / 10-line clean-room rule:
- If combined output is <= 15 lines: prints it directly.
- If combined output is > 15 lines: saves the full raw output to `.logs/<tag>-<ts>.log`
  and prints a <= 10-line summary (status, exit code, total lines, log path, tail lines).

Usage:
  python3 scripts/run_quiet_log.py --tag build -- <command> [args...]
  python3 scripts/run_quiet_log.py -- <command> [args...]
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

MAX_INLINE_LINES = 15
MAX_SUMMARY_LINES = 10


def sanitize_tag(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw.strip()).strip("-")
    return cleaned or "run"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Redirect noisy command output (>15 lines) to .logs/ and print a <=10-line summary."
    )
    parser.add_argument("--tag", default="cmd", help="Short label for the saved log file.")
    parser.add_argument("--log-dir", default=".logs", help="Directory for saved raw logs (default: .logs).")
    parser.add_argument("--max-inline", type=int, default=MAX_INLINE_LINES, help="Inline line cap (default: 15).")
    parser.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to execute (prefix with --).")
    args = parser.parse_args(argv)

    cmd = list(args.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        parser.error("Missing command. Example: python3 scripts/run_quiet_log.py --tag test -- pytest")

    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    lines = proc.stdout.splitlines()
    total = len(lines)

    if total <= args.max_inline:
        if proc.stdout:
            sys.stdout.write(proc.stdout)
            if not proc.stdout.endswith("\n"):
                sys.stdout.write("\n")
        return proc.returncode

    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / f"{sanitize_tag(args.tag)}-{ts}.log"
    log_path.write_text(proc.stdout, encoding="utf-8")

    status = "PASS" if proc.returncode == 0 else "FAIL"
    summary: list[str] = [
        f"[{status}] exit={proc.returncode} | lines={total} (> {args.max_inline}) | saved={log_path}",
        f"cmd: {' '.join(cmd)[:120]}",
        "--- tail (last 6 lines) ---",
    ]
    tail = [ln[:160] for ln in lines[-6:]]
    summary.extend(tail)
    summary.append(f"tip: inspect {log_path} by line range instead of dumping into chat.")
    # Enforce hard <= 10-line cap
    summary = summary[:MAX_SUMMARY_LINES]
    sys.stdout.write("\n".join(summary) + "\n")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
