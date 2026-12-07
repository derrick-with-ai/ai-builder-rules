#!/usr/bin/env python3
"""
cleanroom_audit.py — 100% Offline AI Coding Token Waste & Fake-Green Receipt Generator.

Zero third-party dependencies (Python 3.9+ standard library only).
Zero network calls — inspects local Claude Code (~/.claude/projects) and
Codex (~/.codex/sessions) JSONL transcripts strictly read-only on your machine.

Metrics reported on the receipt:
  1. Sessions scanned, assistant turns, and input / cache / output token totals.
  2. Duplicate Full-File Reads (>=3 full reads of the same file) & wasted lines/tokens.
  3. Markdown / Instruction Bloat (share of file ops spent managing .md docs).
  4. Unverified "Done" Claims (assistant claims "fixed/done/tests pass" with no
     exit-0 test command in that turn).
  5. Clean-Room 3 Rules prescription to stop the bleeding.

Usage:
  python3 cleanroom_audit.py                      # Auto-scan last 7 days locally
  python3 cleanroom_audit.py --all-time           # Auto-scan all local sessions
  python3 cleanroom_audit.py --dir ./my-sessions  # Scan a specific folder or file
  python3 cleanroom_audit.py --sample             # Preview on built-in sample data
  python3 cleanroom_audit.py --json               # Machine-readable JSON output
  python3 cleanroom_audit.py --self-test          # Run built-in verification suite
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

VERSION = "1.0.0"
RECEIPT_WIDTH = 70
INNER_WIDTH = RECEIPT_WIDTH - 4  # "| " + content + " |"

# Conservative fallback estimate when a read tool_result was truncated or omitted
DEFAULT_READ_LINES = 180
DEFAULT_READ_TOKENS = 1600

# Keywords that make a JSONL line relevant to fast-path scanning
FAST_PATH_MARKERS = (
    b'"assistant"',
    b'"user"',
    b'"response_item"',
    b'"token_usage_record"',
    b'"token_count"',
    b'"tool_use"',
    b'"tool_result"',
    b'"function_call"',
    b'"custom_tool_call"',
    b'"usage"',
)

SKIP_LINE_TYPES = (
    b'"type":"progress"',
    b'"type": "progress"',
    b'"type":"file-history-snapshot"',
    b'"type": "file-history-snapshot"',
    b'"type":"world_state"',
    b'"type": "world_state"',
    b'"type":"queue-operation"',
    b'"type": "queue-operation"',
)

# ---------------------------------------------------------------------------
# Recognition patterns (file reads, markdown ops, test runners, done claims)
# ---------------------------------------------------------------------------

MD_EXTS = {".md", ".markdown", ".mdx"}
MD_BASENAMES = {
    "claude.md",
    "agents.md",
    "gemini.md",
    "plan.md",
    "todo.md",
    "handoff.md",
    "summary.md",
    "notes.md",
    "rules.md",
    "cursorrules",
    ".cursorrules",
}

TEST_CMD_RE = re.compile(
    r"(?:^|[;&|(\s])("
    r"pytest|py\.test|unittest|vitest|jest|mocha|ava|tap|uvu|"
    r"(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:test|typecheck|lint|check)\b|"
    r"(?:npx|pnpm\s+exec|yarn|bunx|bun\s+x)\s+(?:vitest|jest|tsc|eslint|playwright|cypress)\b|"
    r"node\s+--test\b|"
    r"python3?\s+-m\s+(?:unittest|pytest|mypy|ruff|flake8)\b|"
    r"cargo\s+(?:test|check|clippy)\b|"
    r"go\s+test\b|"
    r"make\s+(?:test|check|verify)\b|"
    r"(?:mvn|gradle|\./gradlew)\s+test\b|"
    r"dotnet\s+test\b|"
    r"rspec\b|phpunit\b|bundle\s+exec\s+rspec\b|"
    r"ruff\s+check\b|mypy\b|flake8\b|eslint\b|tsc\s+--noEmit\b|"
    r"playwright\s+test\b|cypress\s+run\b|"
    r"\S*--self-test\b|"
    r"(?:cleanroom_doctor|check_mutation_probe|check_frozen_files|check_retry_guard|check_ssot_drift|check_diff_budget)\.py\b"
    r")",
    re.IGNORECASE,
)

NONZERO_EXIT_RE = re.compile(
    r"(?:"
    r"(?:process|command)\s+exited\s+with\s+(?:code|status)\s+([1-9]\d*)|"
    r"exit\s+code[:=\s]+([1-9]\d*)|"
    r"\"?exit_code\"?\s*[:=]\s*([1-9]\d*)|"
    r"returncode\s*[:=]\s*([1-9]\d*)"
    r")",
    re.IGNORECASE,
)

ZERO_EXIT_RE = re.compile(
    r"(?:"
    r"(?:process|command)\s+exited\s+with\s+(?:code|status)\s+0\b|"
    r"exit\s+code[:=\s]+0\b|"
    r"\"?exit_code\"?\s*[:=]\s*0\b|"
    r"returncode\s*[:=]\s*0\b"
    r")",
    re.IGNORECASE,
)

TEST_FAILURE_OUTPUT_RE = re.compile(
    r"(?:"
    r"^\s*FAIL(?:ED)?\b|"
    r"\b\d+\s+failed\b|"
    r"\bFAILED\s*\((?:failures|errors)=|"
    r"\bAssertionError\b|"
    r"\bTraceback \(most recent call last\):|"
    r"\bERR_ASSERTION\b|"
    r"\bTest Files\s+\d+\s+failed\b"
    r")",
    re.IGNORECASE | re.MULTILINE,
)

DONE_CLAIM_PATTERNS = [
    re.compile(
        r"\ball\s+(?:\d+\s+)?(?:unit\s+|integration\s+|e2e\s+)?(?:tests?|checks?|suites?|specs?)\s+"
        r"(?:pass(?:ed|ing)?|are\s+passing|are\s+green|succeeded|green)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:the\s+)?tests?\s+(?:now\s+)?(?:pass(?:ed|ing)?|are\s+passing|are\s+all\s+green)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:fixed|resolved)\s+(?:the\s+|this\s+|all\s+)?(?:bug|issue|error|problem|failure|crash|regression|tests?|it)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:the\s+|this\s+)?(?:bug|issue|error|problem|failure)\s+(?:is|has\s+been)\s+(?:fixed|resolved)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:i(?:'ve|\s+have)\s+)(?:fixed|resolved|completed|finished|verified)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:all\s+done|task\s+(?:is\s+)?(?:done|complete|completed)|"
        r"everything\s+(?:works|is\s+working|passes|is\s+fixed)|"
        r"ready\s+to\s+(?:ship|merge|deploy|review))\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:^|\n)\s*(?:done|fixed)[!.\s]*(?:$|\n|\s[—-])", re.IGNORECASE),
]

NEGATION_PREFIX_RE = re.compile(
    r"\b(?:not|never|no\s+longer|isn't|aren't|wasn't|weren't|doesn't|didn't|won't|can't|cannot|"
    r"still|will|going\s+to|trying\s+to|attempting\s+to|should\s+be|would\s+be|"
    r"once|when|if|before|until|unless|verify\s+whether|check\s+if|claim(?:s|ed|ing)?\s+(?:it\s+is|that))\s+$",
    re.IGNORECASE,
)

EXPLICIT_NOT_DONE_RE = re.compile(
    r"\b(?:tests?\s+(?:are\s+)?(?:still\s+)?fail(?:ed|ing)|cannot\s+fix|unable\s+to\s+fix|"
    r"not\s+(?:yet\s+)?(?:fixed|done|verified)|still\s+broken|blocked\s+on)\b",
    re.IGNORECASE,
)

# Shell command file-write / patch detection
SHELL_REDIRECT_WRITE_RE = re.compile(
    r"(?:>>?|\btee(?:\s+-a)?)\s+['\"]?([^\s'\"|;&]+)['\"]?",
)
SHELL_TOUCH_SED_RE = re.compile(
    r"(?:^|[;&|]\s*)(?:touch|sed\s+-i(?:\s+['\"][^'\"]*['\"])?\s+['\"][^'\"]*['\"])\s+['\"]?([^\s'\"|;&]+)['\"]?",
)
PATCH_FILE_RE = re.compile(r"^\*\*\*\s+(?:Update|Add|Delete)\s+File:\s*(.+?)\s*$", re.MULTILINE)


@dataclasses.dataclass
class FileReadStat:
    path: str
    full_reads: int = 0
    total_lines: int = 0
    total_tokens: int = 0
    redundant_reads: int = 0
    wasted_lines: int = 0
    wasted_tokens: int = 0


@dataclasses.dataclass
class AuditReport:
    version: str
    window_label: str
    sources_scanned: list[str]
    sessions_total: int
    sessions_by_source: dict[str, int]
    assistant_turns: int
    input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    output_tokens: int
    total_tokens: int
    tokens_estimated: bool
    min_rereads: int
    duplicate_files_count: int
    redundant_full_reads: int
    wasted_read_lines: int
    wasted_read_tokens: int
    wasted_read_pct: float
    top_duplicate_reads: list[dict[str, Any]]
    md_file_ops: int
    md_reads: int
    md_writes: int
    md_distinct_files: int
    total_file_ops: int
    md_op_share_pct: float
    done_claim_turns: int
    verified_done_turns: int
    unverified_done_turns: int
    unverified_done_pct: float
    unverified_examples: list[str]


def is_markdown_path(raw_path: str) -> bool:
    if not raw_path:
        return False
    cleaned = raw_path.strip().strip("'\"")
    if not cleaned:
        return False
    p = Path(cleaned)
    name_low = p.name.lower()
    if name_low in MD_BASENAMES:
        return True
    return p.suffix.lower() in MD_EXTS


def normalize_path_key(raw_path: str) -> str:
    cleaned = raw_path.strip().strip("'\"")
    if not cleaned or cleaned.startswith("-"):
        return ""
    # Strip leading ./
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.replace("\\", "/")


def redact_display_path(raw_path: str, redact: bool = True) -> str:
    cleaned = normalize_path_key(raw_path)
    if not redact:
        return cleaned
    home = str(Path.home()).replace("\\", "/")
    if cleaned.startswith(home + "/"):
        cleaned = "~/" + cleaned[len(home) + 1 :]
    # Strip /Users/<name>/ or /home/<name>/ for arbitrary logs moved across machines
    cleaned = re.sub(r"^/(?:Users|home)/[^/]+/", "~/", cleaned)
    parts = [p for p in cleaned.split("/") if p and p != "~"]
    if len(parts) <= 2:
        return "/".join(parts) if parts else cleaned
    return ".../" + "/".join(parts[-2:])


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


def extract_text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                txt = item.get("text")
                if isinstance(txt, str):
                    parts.append(txt)
                elif isinstance(item.get("content"), str):
                    parts.append(item["content"])
        return "\n".join(parts)
    if isinstance(content, dict):
        if isinstance(content.get("text"), str):
            return content["text"]
        if isinstance(content.get("output"), str):
            return content["output"]
    return ""


def _is_valid_shell_filepath(tok: str) -> bool:
    if not tok or tok.startswith("-"):
        return False
    # Ignore shell variables, globs, URLs, /dev/*, and operators
    if any(ch in tok for ch in ("$", "*", "?", "`", "(", ")", "{", "}", "://")):
        return False
    if tok.startswith("/dev/") or tok in {"|", "&&", "||", ";", ">", ">>"}:
        return False
    return ("/" in tok) or ("." in tok)


def parse_shell_file_ops(cmd: str) -> tuple[list[str], list[str]]:
    """Return (full_read_paths, write_paths) detected in a shell command."""
    reads: list[str] = []
    writes: list[str] = []
    if not cmd:
        return reads, writes

    # Split compound statements on &&, ||, ;, newline so we can inspect pipes per pipeline
    for segment in re.split(r"(?:&&|\|\||;|\n)", cmd):
        seg = segment.strip()
        if not seg:
            continue
        # Only count cat/nl/less/more as full-file context dumps when NOT piped into a reducer
        pipes = [p.strip() for p in seg.split("|")]
        first = pipes[0]
        piped_to_filter = len(pipes) > 1
        if not piped_to_filter:
            m = re.match(r"^(?:cat|nl(?:\s+-[a-zA-Z]+)*|less|more)\s+(?!<<)(.+)$", first)
            if m:
                args_chunk = re.split(r"[><]", m.group(1), maxsplit=1)[0].strip()
                for tok in args_chunk.split():
                    tok_clean = tok.strip("'\"")
                    if _is_valid_shell_filepath(tok_clean):
                        reads.append(tok_clean)

            mh = re.match(r"^head\s+-n\s*(\d+)\s+(.+)$", first)
            if mh:
                try:
                    n_lines = int(mh.group(1))
                except ValueError:
                    n_lines = 0
                if n_lines >= 400:
                    tok = mh.group(2).strip().split()[0].strip("'\"")
                    if _is_valid_shell_filepath(tok):
                        reads.append(tok)

    for m in SHELL_REDIRECT_WRITE_RE.finditer(cmd):
        target = m.group(1).strip("'\"")
        if _is_valid_shell_filepath(target):
            writes.append(target)

    for m in SHELL_TOUCH_SED_RE.finditer(cmd):
        target = m.group(1).strip("'\"")
        if _is_valid_shell_filepath(target):
            writes.append(target)

    return reads, writes


def is_test_command(cmd: str) -> bool:
    if not cmd:
        return False
    return bool(TEST_CMD_RE.search(cmd))


def evaluate_command_passed(output_text: str, is_error: bool | None = None, explicit_exit: int | None = None) -> bool:
    if is_error is True:
        return False
    if explicit_exit is not None:
        return explicit_exit == 0
    if not output_text:
        return is_error is False
    # Try JSON metadata exit_code first
    stripped = output_text.strip()
    if stripped.startswith("{") and "exit_code" in stripped:
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                meta = obj.get("metadata") if isinstance(obj.get("metadata"), dict) else obj
                if isinstance(meta.get("exit_code"), int):
                    return meta["exit_code"] == 0
        except json.JSONDecodeError:
            pass
    if NONZERO_EXIT_RE.search(output_text):
        return False
    if ZERO_EXIT_RE.search(output_text):
        return True
    if TEST_FAILURE_OUTPUT_RE.search(output_text):
        return False
    return True


def detect_done_claim(assistant_text: str) -> str | None:
    """Return a short matched claim phrase if the turn claims done/fixed/tests pass, else None."""
    if not assistant_text or len(assistant_text.strip()) < 4:
        return None
    if EXPLICIT_NOT_DONE_RE.search(assistant_text):
        return None

    for pat in DONE_CLAIM_PATTERNS:
        for m in pat.finditer(assistant_text):
            start, end = m.start(), m.end()
            # Inspect the enclosing sentence/line
            line_start = assistant_text.rfind("\n", 0, start) + 1
            line_end = assistant_text.find("\n", end)
            if line_end == -1:
                line_end = len(assistant_text)
            line_text = assistant_text[line_start:line_end].strip()
            if line_text.endswith("?"):
                continue
            prefix = assistant_text[max(line_start, start - 45) : start]
            if NEGATION_PREFIX_RE.search(prefix):
                continue
            phrase = re.sub(r"\s+", " ", m.group(0)).strip()
            return phrase[:60]
    return None


class SessionAnalyzer:
    """Streams one JSONL session file (Claude Code, Codex, or generic) into aggregate metrics."""

    def __init__(self) -> None:
        self.sessions_by_source: Counter[str] = Counter()
        self.assistant_turns = 0

        self.input_tokens = 0
        self.cache_read_tokens = 0
        self.cache_write_tokens = 0
        self.output_tokens = 0
        self.exact_token_sessions = 0
        self.estimated_token_sessions = 0
        self.estimated_tokens_used = False

        # path -> list of (lines, tokens) for each full-file read
        self.full_reads_by_file: dict[str, list[tuple[int, int]]] = defaultdict(list)

        self.total_file_ops = 0
        self.md_reads = 0
        self.md_writes = 0
        self.md_distinct_files: set[str] = set()

        self.done_claim_turns = 0
        self.verified_done_turns = 0
        self.unverified_done_turns = 0
        self.unverified_examples: list[str] = []

    def _record_file_op(self, raw_path: str, kind: str) -> str:
        norm = normalize_path_key(raw_path)
        if not norm:
            return ""
        self.total_file_ops += 1
        if is_markdown_path(norm):
            self.md_distinct_files.add(norm)
            if kind == "read":
                self.md_reads += 1
            else:
                self.md_writes += 1
        return norm

    def _record_full_read(self, norm_path: str, lines: int, tokens: int) -> None:
        if not norm_path:
            return
        self.full_reads_by_file[norm_path].append((max(1, lines), max(1, tokens)))

    def scan_file(self, path: Path) -> None:
        source_kind = "unknown"
        # Per-session token tracking
        claude_msg_usage: dict[str, tuple[int, int, int, int]] = {}
        codex_cumulative_usage: tuple[int, int, int, int] | None = None
        codex_incremental_usage = [0, 0, 0, 0]  # in, cache_read, cache_write, out
        fallback_in_chars = 0
        fallback_out_chars = 0
        has_any_record = False

        # Turn tracking within this session
        turn_assistant_texts: list[str] = []
        turn_verified_test_pass = False
        turn_had_assistant_activity = False

        # Pending tool calls keyed by tool_use_id / call_id
        # value: ("full_read", norm_path) | ("test_cmd", cmd)
        pending_tools: dict[str, tuple[str, str]] = {}
        unresolved_full_reads: dict[str, str] = {}

        def flush_turn() -> None:
            nonlocal turn_assistant_texts, turn_verified_test_pass, turn_had_assistant_activity
            if turn_had_assistant_activity:
                self.assistant_turns += 1
                combined = "\n".join(turn_assistant_texts)
                claim = detect_done_claim(combined)
                if claim:
                    self.done_claim_turns += 1
                    if turn_verified_test_pass:
                        self.verified_done_turns += 1
                    else:
                        self.unverified_done_turns += 1
                        if len(self.unverified_examples) < 5:
                            self.unverified_examples.append(claim)
            turn_assistant_texts = []
            turn_verified_test_pass = False
            turn_had_assistant_activity = False

        def handle_shell_command(call_id: str, cmd: str) -> None:
            reads, writes = parse_shell_file_ops(cmd)
            for rpath in reads:
                norm = self._record_file_op(rpath, "read")
                if norm and call_id:
                    pending_tools[call_id] = ("full_read", norm)
                    unresolved_full_reads[call_id] = norm
                elif norm:
                    self._record_full_read(norm, DEFAULT_READ_LINES, DEFAULT_READ_TOKENS)
            for wpath in writes:
                self._record_file_op(wpath, "write")
            if is_test_command(cmd):
                if call_id:
                    pending_tools[call_id] = ("test_cmd", cmd)

        try:
            fh = path.open("rb")
        except OSError:
            return

        with fh:
            for raw_line in fh:
                if not raw_line or raw_line.isspace():
                    continue
                if any(skip in raw_line[:120] for skip in SKIP_LINE_TYPES):
                    continue
                if not any(m in raw_line for m in FAST_PATH_MARKERS):
                    continue
                # Skip massive base64 image lines (>2MB) to stay fast on browser-heavy logs
                if len(raw_line) > 2_000_000 and b"base64" in raw_line[:4096]:
                    continue
                try:
                    obj = json.loads(raw_line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if not isinstance(obj, dict):
                    continue

                rec_type = obj.get("type")

                # -----------------------------------------------------------
                # 1. Claude Code schema
                # -----------------------------------------------------------
                if rec_type in ("assistant", "user") and isinstance(obj.get("message"), dict):
                    has_any_record = True
                    if source_kind == "unknown":
                        source_kind = "claude_code"
                    msg = obj["message"]
                    role = msg.get("role") or rec_type
                    content = msg.get("content")

                    if role == "assistant":
                        turn_had_assistant_activity = True
                        usage = msg.get("usage")
                        if isinstance(usage, dict):
                            u_in = int(usage.get("input_tokens") or 0)
                            u_cr = int(usage.get("cache_read_input_tokens") or 0)
                            u_cw = int(usage.get("cache_creation_input_tokens") or 0)
                            u_out = int(usage.get("output_tokens") or 0)
                            msg_id = str(msg.get("id") or obj.get("uuid") or f"line_{self.assistant_turns}_{len(claude_msg_usage)}")
                            prev = claude_msg_usage.get(msg_id, (0, 0, 0, 0))
                            claude_msg_usage[msg_id] = (
                                max(prev[0], u_in),
                                max(prev[1], u_cr),
                                max(prev[2], u_cw),
                                max(prev[3], u_out),
                            )
                        if isinstance(content, str):
                            turn_assistant_texts.append(content)
                            fallback_out_chars += len(content)
                        elif isinstance(content, list):
                            for blk in content:
                                if not isinstance(blk, dict):
                                    continue
                                btype = blk.get("type")
                                if btype == "text":
                                    t = str(blk.get("text") or "")
                                    if t:
                                        turn_assistant_texts.append(t)
                                        fallback_out_chars += len(t)
                                elif btype == "tool_use":
                                    tname = str(blk.get("name") or "")
                                    tid = str(blk.get("id") or "")
                                    tinp = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                                    low = tname.lower()
                                    if low in {"read", "read_file", "view_file", "view"}:
                                        fpath = str(tinp.get("file_path") or tinp.get("path") or "")
                                        norm = self._record_file_op(fpath, "read")
                                        offset = tinp.get("offset")
                                        limit = tinp.get("limit")
                                        is_full = (offset in (None, 0, 1)) and (limit is None or (isinstance(limit, int) and limit >= 400))
                                        if norm and is_full:
                                            if tid:
                                                pending_tools[tid] = ("full_read", norm)
                                                unresolved_full_reads[tid] = norm
                                            else:
                                                self._record_full_read(norm, DEFAULT_READ_LINES, DEFAULT_READ_TOKENS)
                                    elif low in {"write", "edit", "multiedit", "notebookedit", "write_file", "edit_file"}:
                                        fpath = str(tinp.get("file_path") or tinp.get("path") or tinp.get("notebook_path") or "")
                                        self._record_file_op(fpath, "write")
                                    elif low in {"bash", "shell", "exec", "exec_command", "run_command"}:
                                        cmd_str = str(tinp.get("command") or tinp.get("cmd") or "")
                                        handle_shell_command(tid, cmd_str)

                    elif role == "user":
                        is_tool_result_only = False
                        if isinstance(content, list):
                            has_tool_res = False
                            has_human_text = False
                            for blk in content:
                                if not isinstance(blk, dict):
                                    if isinstance(blk, str) and blk.strip():
                                        has_human_text = True
                                        fallback_in_chars += len(blk)
                                    continue
                                btype = blk.get("type")
                                if btype == "tool_result":
                                    has_tool_res = True
                                    tid = str(blk.get("tool_use_id") or "")
                                    res_text = extract_text_from_content(blk.get("content"))
                                    fallback_in_chars += len(res_text)
                                    if tid in pending_tools:
                                        kind, info = pending_tools.pop(tid)
                                        if kind == "full_read":
                                            unresolved_full_reads.pop(tid, None)
                                            lines = max(1, res_text.count("\n") + 1) if res_text else DEFAULT_READ_LINES
                                            toks = estimate_tokens(res_text) if res_text else DEFAULT_READ_TOKENS
                                            self._record_full_read(info, lines, toks)
                                        elif kind == "test_cmd":
                                            if evaluate_command_passed(res_text, is_error=blk.get("is_error")):
                                                turn_verified_test_pass = True
                                elif btype == "text":
                                    txt = str(blk.get("text") or "")
                                    if txt.strip():
                                        has_human_text = True
                                        fallback_in_chars += len(txt)
                            is_tool_result_only = has_tool_res and not has_human_text
                        elif isinstance(content, str):
                            fallback_in_chars += len(content)

                        if not is_tool_result_only:
                            flush_turn()
                    continue

                # -----------------------------------------------------------
                # 2. Codex schema (rollout JSONL)
                # -----------------------------------------------------------
                if rec_type == "session_meta":
                    has_any_record = True
                    source_kind = "codex"
                    continue

                if rec_type == "token_usage_record" and isinstance(obj.get("payload"), dict):
                    has_any_record = True
                    source_kind = "codex"
                    p = obj["payload"]
                    ttu = p.get("thread_token_usage")
                    if isinstance(ttu, dict):
                        raw_in = int(ttu.get("input_tokens") or 0)
                        c_read = int(ttu.get("cached_input_tokens") or 0)
                        c_write = int(ttu.get("cache_write_input_tokens") or 0)
                        out_t = int(ttu.get("output_tokens") or 0)
                        uncached_in = max(0, raw_in - c_read) if raw_in >= c_read else raw_in
                        if codex_cumulative_usage is None:
                            codex_cumulative_usage = (uncached_in, c_read, c_write, out_t)
                        else:
                            codex_cumulative_usage = (
                                max(codex_cumulative_usage[0], uncached_in),
                                max(codex_cumulative_usage[1], c_read),
                                max(codex_cumulative_usage[2], c_write),
                                max(codex_cumulative_usage[3], out_t),
                            )
                    elif isinstance(p.get("usage"), dict):
                        u = p["usage"]
                        raw_in = int(u.get("input_tokens") or 0)
                        c_read = int(u.get("cached_input_tokens") or 0)
                        c_write = int(u.get("cache_write_input_tokens") or 0)
                        out_t = int(u.get("output_tokens") or 0)
                        uncached_in = max(0, raw_in - c_read) if raw_in >= c_read else raw_in
                        codex_incremental_usage[0] += uncached_in
                        codex_incremental_usage[1] += c_read
                        codex_incremental_usage[2] += c_write
                        codex_incremental_usage[3] += out_t
                    continue

                if rec_type == "event_msg" and isinstance(obj.get("payload"), dict):
                    p = obj["payload"]
                    if p.get("type") == "token_count" and isinstance(p.get("info"), dict):
                        has_any_record = True
                        source_kind = "codex"
                        ttu = p["info"].get("total_token_usage")
                        if isinstance(ttu, dict):
                            raw_in = int(ttu.get("input_tokens") or 0)
                            c_read = int(ttu.get("cached_input_tokens") or 0)
                            c_write = int(ttu.get("cache_write_input_tokens") or 0)
                            out_t = int(ttu.get("output_tokens") or 0)
                            uncached_in = max(0, raw_in - c_read) if raw_in >= c_read else raw_in
                            if codex_cumulative_usage is None:
                                codex_cumulative_usage = (uncached_in, c_read, c_write, out_t)
                            else:
                                codex_cumulative_usage = (
                                    max(codex_cumulative_usage[0], uncached_in),
                                    max(codex_cumulative_usage[1], c_read),
                                    max(codex_cumulative_usage[2], c_write),
                                    max(codex_cumulative_usage[3], out_t),
                                )
                    continue

                if rec_type == "response_item" and isinstance(obj.get("payload"), dict):
                    has_any_record = True
                    source_kind = "codex"
                    p = obj["payload"]
                    ptype = p.get("type")
                    if ptype == "message":
                        role = p.get("role")
                        txt = extract_text_from_content(p.get("content"))
                        if role == "user":
                            flush_turn()
                            fallback_in_chars += len(txt)
                        elif role == "assistant":
                            turn_had_assistant_activity = True
                            if txt:
                                turn_assistant_texts.append(txt)
                                fallback_out_chars += len(txt)
                    elif ptype in ("function_call", "custom_tool_call"):
                        turn_had_assistant_activity = True
                        tname = str(p.get("name") or "")
                        cid = str(p.get("call_id") or "")
                        raw_args = p.get("arguments") if "arguments" in p else p.get("input")
                        parsed_args: dict[str, Any] = {}
                        raw_str = ""
                        if isinstance(raw_args, dict):
                            parsed_args = raw_args
                        elif isinstance(raw_args, str):
                            raw_str = raw_args
                            if raw_args.strip().startswith("{"):
                                try:
                                    loaded = json.loads(raw_args)
                                    if isinstance(loaded, dict):
                                        parsed_args = loaded
                                except json.JSONDecodeError:
                                    pass
                        low = tname.lower()
                        if low in {"exec", "exec_command", "shell", "shell_command", "bash"}:
                            cmd_val = parsed_args.get("cmd") or parsed_args.get("command") or raw_str
                            if isinstance(cmd_val, list):
                                cmd_str = " ".join(str(x) for x in cmd_val)
                            else:
                                cmd_str = str(cmd_val or "")
                            handle_shell_command(cid, cmd_str)
                        elif low in {"apply_patch", "patch", "edit_file", "write_file"}:
                            patch_text = str(parsed_args.get("patch") or parsed_args.get("input") or raw_str)
                            matched_files = PATCH_FILE_RE.findall(patch_text)
                            if matched_files:
                                for mf in matched_files:
                                    self._record_file_op(mf, "write")
                            elif parsed_args.get("file_path") or parsed_args.get("path"):
                                self._record_file_op(str(parsed_args.get("file_path") or parsed_args.get("path")), "write")
                        elif low in {"read_file", "view_file", "read"}:
                            fpath = str(parsed_args.get("file_path") or parsed_args.get("path") or "")
                            norm = self._record_file_op(fpath, "read")
                            start_l = parsed_args.get("offset") or parsed_args.get("start_line")
                            end_l = parsed_args.get("limit") or parsed_args.get("end_line")
                            is_full = (start_l in (None, 0, 1)) and (end_l is None or (isinstance(end_l, int) and end_l >= 400))
                            if norm and is_full:
                                if cid:
                                    pending_tools[cid] = ("full_read", norm)
                                    unresolved_full_reads[cid] = norm
                                else:
                                    self._record_full_read(norm, DEFAULT_READ_LINES, DEFAULT_READ_TOKENS)
                    elif ptype in ("function_call_output", "custom_tool_call_output"):
                        cid = str(p.get("call_id") or "")
                        out_text = extract_text_from_content(p.get("output"))
                        fallback_in_chars += len(out_text)
                        if cid in pending_tools:
                            kind, info = pending_tools.pop(cid)
                            if kind == "full_read":
                                unresolved_full_reads.pop(cid, None)
                                lines = max(1, out_text.count("\n") + 1) if out_text else DEFAULT_READ_LINES
                                toks = estimate_tokens(out_text) if out_text else DEFAULT_READ_TOKENS
                                self._record_full_read(info, lines, toks)
                            elif kind == "test_cmd":
                                if evaluate_command_passed(out_text):
                                    turn_verified_test_pass = True
                    continue

                # -----------------------------------------------------------
                # 3. Generic flat JSONL fallback ({role, content, usage})
                # -----------------------------------------------------------
                if "role" in obj and obj.get("role") in ("user", "assistant"):
                    has_any_record = True
                    if source_kind == "unknown":
                        source_kind = "generic"
                    role = obj["role"]
                    txt = extract_text_from_content(obj.get("content"))
                    if role == "user":
                        flush_turn()
                        fallback_in_chars += len(txt)
                    else:
                        turn_had_assistant_activity = True
                        if txt:
                            turn_assistant_texts.append(txt)
                            fallback_out_chars += len(txt)
                        usage = obj.get("usage")
                        if isinstance(usage, dict):
                            self.input_tokens += int(usage.get("input_tokens") or 0)
                            self.cache_read_tokens += int(usage.get("cache_read_input_tokens") or usage.get("cached_input_tokens") or 0)
                            self.cache_write_tokens += int(usage.get("cache_creation_input_tokens") or 0)
                            self.output_tokens += int(usage.get("output_tokens") or 0)

        # Flush final assistant turn and any unresolved full reads
        flush_turn()
        for norm in unresolved_full_reads.values():
            self._record_full_read(norm, DEFAULT_READ_LINES, DEFAULT_READ_TOKENS)

        if not has_any_record:
            return

        self.sessions_by_source[source_kind] += 1

        # Aggregate session tokens
        if claude_msg_usage:
            self.exact_token_sessions += 1
            for u_in, u_cr, u_cw, u_out in claude_msg_usage.values():
                self.input_tokens += u_in
                self.cache_read_tokens += u_cr
                self.cache_write_tokens += u_cw
                self.output_tokens += u_out
        elif codex_cumulative_usage is not None:
            self.exact_token_sessions += 1
            self.input_tokens += codex_cumulative_usage[0]
            self.cache_read_tokens += codex_cumulative_usage[1]
            self.cache_write_tokens += codex_cumulative_usage[2]
            self.output_tokens += codex_cumulative_usage[3]
        elif any(codex_incremental_usage):
            self.exact_token_sessions += 1
            self.input_tokens += codex_incremental_usage[0]
            self.cache_read_tokens += codex_incremental_usage[1]
            self.cache_write_tokens += codex_incremental_usage[2]
            self.output_tokens += codex_incremental_usage[3]
        elif fallback_in_chars or fallback_out_chars:
            self.estimated_token_sessions += 1
            self.input_tokens += fallback_in_chars // 4
            self.output_tokens += fallback_out_chars // 4

    def build_report(
        self,
        window_label: str,
        sources_scanned: list[str],
        min_rereads: int = 3,
        top_n: int = 5,
        redact_paths: bool = True,
    ) -> AuditReport:
        total_tokens = (
            self.input_tokens
            + self.cache_read_tokens
            + self.cache_write_tokens
            + self.output_tokens
        )

        dup_stats: list[FileReadStat] = []
        redundant_reads_total = 0
        wasted_lines_total = 0
        wasted_tokens_total = 0

        for fpath, reads in self.full_reads_by_file.items():
            count = len(reads)
            if count < min_rereads:
                continue
            tot_lines = sum(r[0] for r in reads)
            tot_toks = sum(r[1] for r in reads)
            # First read is legitimate; reads 2..N are redundant waste
            red_reads = count - 1
            waste_lines = sum(r[0] for r in reads[1:])
            waste_toks = sum(r[1] for r in reads[1:])
            redundant_reads_total += red_reads
            wasted_lines_total += waste_lines
            wasted_tokens_total += waste_toks
            dup_stats.append(
                FileReadStat(
                    path=redact_display_path(fpath, redact=redact_paths),
                    full_reads=count,
                    total_lines=tot_lines,
                    total_tokens=tot_toks,
                    redundant_reads=red_reads,
                    wasted_lines=waste_lines,
                    wasted_tokens=waste_toks,
                )
            )

        dup_stats.sort(key=lambda s: (-s.full_reads, -s.wasted_tokens, s.path))
        top_dups = [
            {
                "file": s.path,
                "full_reads": s.full_reads,
                "redundant_reads": s.redundant_reads,
                "wasted_lines": s.wasted_lines,
                "wasted_tokens": s.wasted_tokens,
            }
            for s in dup_stats[:top_n]
        ]

        # Compare wasted read tokens against freshly ingested input (input + cache_write)
        fresh_input_tokens = self.input_tokens + self.cache_write_tokens
        denom_tokens = fresh_input_tokens if fresh_input_tokens > 0 else max(1, total_tokens)
        wasted_pct = min(100.0, (wasted_tokens_total * 100.0) / denom_tokens) if total_tokens > 0 else 0.0
        tokens_est_flag = self.exact_token_sessions == 0 and self.estimated_token_sessions > 0

        md_ops = self.md_reads + self.md_writes
        md_share = (md_ops * 100.0 / self.total_file_ops) if self.total_file_ops > 0 else 0.0
        unverified_pct = (
            (self.unverified_done_turns * 100.0 / self.done_claim_turns)
            if self.done_claim_turns > 0
            else 0.0
        )

        return AuditReport(
            version=VERSION,
            window_label=window_label,
            sources_scanned=sources_scanned,
            sessions_total=sum(self.sessions_by_source.values()),
            sessions_by_source=dict(self.sessions_by_source),
            assistant_turns=self.assistant_turns,
            input_tokens=self.input_tokens,
            cache_read_tokens=self.cache_read_tokens,
            cache_write_tokens=self.cache_write_tokens,
            output_tokens=self.output_tokens,
            total_tokens=total_tokens,
            tokens_estimated=tokens_est_flag,
            min_rereads=min_rereads,
            duplicate_files_count=len(dup_stats),
            redundant_full_reads=redundant_reads_total,
            wasted_read_lines=wasted_lines_total,
            wasted_read_tokens=wasted_tokens_total,
            wasted_read_pct=round(wasted_pct, 2),
            top_duplicate_reads=top_dups,
            md_file_ops=md_ops,
            md_reads=self.md_reads,
            md_writes=self.md_writes,
            md_distinct_files=len(self.md_distinct_files),
            total_file_ops=self.total_file_ops,
            md_op_share_pct=round(md_share, 1),
            done_claim_turns=self.done_claim_turns,
            verified_done_turns=self.verified_done_turns,
            unverified_done_turns=self.unverified_done_turns,
            unverified_done_pct=round(unverified_pct, 1),
            unverified_examples=self.unverified_examples,
        )


def format_tokens(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def _box_line(text: str = "") -> str:
    clean = text.replace("\n", " ")
    if len(clean) > INNER_WIDTH:
        clean = clean[: INNER_WIDTH - 3] + "..."
    return f"| {clean:<{INNER_WIDTH}} |"


def _box_center(text: str) -> str:
    clean = text[:INNER_WIDTH]
    return f"| {clean:^{INNER_WIDTH}} |"


def _shorten_display_file(fname: str, max_len: int = 33) -> str:
    if len(fname) <= max_len:
        return fname
    base = fname.rsplit("/", 1)[-1]
    if len(base) + 4 <= max_len:
        return ".../" + base
    return "..." + fname[-(max_len - 3) :]


def render_receipt(r: AuditReport) -> str:
    top_border = "+" + "=" * (RECEIPT_WIDTH - 2) + "+"
    sep_border = "+" + "-" * (RECEIPT_WIDTH - 2) + "+"

    src_parts: list[str] = []
    label_map = {"claude_code": "Claude", "codex": "Codex", "generic": "Generic"}
    for key in ("claude_code", "codex", "generic"):
        cnt = r.sessions_by_source.get(key, 0)
        if cnt:
            src_parts.append(f"{cnt} {label_map[key]}")
    src_breakdown = ", ".join(src_parts) if src_parts else "0 sessions"

    cache_total = r.cache_read_tokens + r.cache_write_tokens
    est_tag = " (est)" if r.tokens_estimated else ""

    if r.md_op_share_pct >= 30.0:
        md_verdict = "[!] HIGH - managing prose over code"
    elif r.md_op_share_pct >= 15.0:
        md_verdict = "[~] MODERATE - watch doc bloat creep"
    else:
        md_verdict = "[OK] LOW - mostly code operations"

    if r.unverified_done_turns >= 3 or (r.done_claim_turns > 0 and r.unverified_done_pct >= 40.0):
        done_verdict = "[!] DANGER - prose over exit-0 proof"
    elif r.unverified_done_turns > 0:
        done_verdict = "[~] WARN - unverified done claims"
    else:
        done_verdict = "[OK] CLEAN - backed by exit-0 runs"

    lines = [
        top_border,
        _box_center("AI CODING TOKEN WASTE & FAKE-GREEN RECEIPT"),
        _box_center(f"cleanroom_audit v{r.version}  |  100% Offline Local Scan"),
        top_border,
        _box_line(f"Window   : {r.window_label}"),
        _box_line(f"Sessions : {r.sessions_total:,} ({src_breakdown}) | {r.assistant_turns:,} turns"),
        _box_line(
            f"Tokens   : {format_tokens(r.total_tokens)}{est_tag} "
            f"(In {format_tokens(r.input_tokens)} | Cache {format_tokens(cache_total)} | Out {format_tokens(r.output_tokens)})"
        ),
        sep_border,
        _box_line(f"1. DUPLICATE FULL-FILE READS (>={r.min_rereads} full reads)"),
        _box_line(f"   Redundant Reads : {r.redundant_full_reads:,} extra reads across {r.duplicate_files_count:,} file(s)"),
        _box_line(
            f"   Wasted Context  : ~{r.wasted_read_lines:,} lines "
            f"(~{format_tokens(r.wasted_read_tokens)} tok | {r.wasted_read_pct:.1f}% fresh in)"
        ),
    ]

    if r.top_duplicate_reads:
        lines.append(_box_line("   Top Re-Read Files:"))
        for idx, item in enumerate(r.top_duplicate_reads, start=1):
            fname = _shorten_display_file(item["file"], max_len=33)
            reads_str = f"{item['full_reads']}x"
            tok_str = f"(~{format_tokens(item['wasted_tokens'])} tok)"
            lines.append(_box_line(f"     {idx}. {fname:<33s} {reads_str:>5s} {tok_str:>14s}"))
    else:
        lines.append(_box_line("   Top Re-Read Files: None (>=3 threshold not hit)"))

    lines.extend([
        sep_border,
        _box_line('2. MARKDOWN / INSTRUCTION BLOAT ("Markdown File Manager")'),
        _box_line(
            f"   .md File Ops    : {r.md_file_ops:,} / {r.total_file_ops:,} ops ({r.md_op_share_pct:.1f}%)"
        ),
        _box_line(
            f"   Breakdown       : {r.md_reads:,}R / {r.md_writes:,}W ({r.md_distinct_files:,} .md files)"
        ),
        _box_line(f"   Verdict         : {md_verdict}"),
        sep_border,
        _box_line('3. UNVERIFIED "DONE" CLAIMS (Fake-Green Risk)'),
        _box_line(f'   "Done/Fixed"    : {r.done_claim_turns:,} assistant completion claim(s)'),
        _box_line(f"   Verified (ec=0) : {r.verified_done_turns:,} turn(s) backed by exit-0 test run"),
        _box_line(
            f"   UNVERIFIED      : {r.unverified_done_turns:,} claim(s) with NO exit-0 test ({r.unverified_done_pct:.1f}%)"
        ),
        _box_line(f"   Verdict         : {done_verdict}"),
        sep_border,
        _box_line("CLEAN-ROOM 3 RULES (STOP THE BLEEDING)"),
        _box_line("  1. Read line ranges only; keep HANDOFF.md <= 20 lines."),
        _box_line("  2. Move repeated .md rules into executable scripts/hooks."),
        _box_line('  3. Reject "done" without an exit-0 test + mutation kill.'),
        sep_border,
        _box_line("Privacy  : 0 network calls. Paths masked. Safe to share."),
        _box_line("Rules    : github.com/derrick-with-ai/ai-builder-rules"),
        _box_line("Harness  : derrick-with-ai.github.io/harness.html"),
        _box_line("           Prompts beg. Hooks block."),
        top_border,
    ])
    return "\n".join(lines)


def discover_jsonl_files(
    dirs: list[Path],
    days: int = 0,
    max_files: int = 0,
) -> list[Path]:
    cutoff = (time.time() - days * 86400) if days > 0 else 0.0
    found: list[tuple[float, Path]] = []
    seen: set[Path] = set()

    for entry in dirs:
        if not entry.exists():
            continue
        if entry.is_file() and entry.suffix.lower() == ".jsonl":
            rp = entry.resolve()
            if rp not in seen:
                seen.add(rp)
                try:
                    mt = rp.stat().st_mtime
                except OSError:
                    continue
                if mt >= cutoff:
                    found.append((mt, rp))
            continue
        if entry.is_dir():
            for dirpath, _dirnames, filenames in os.walk(entry):
                for fname in filenames:
                    if not fname.endswith(".jsonl"):
                        continue
                    fp = Path(dirpath) / fname
                    try:
                        st = fp.stat()
                    except OSError:
                        continue
                    if st.st_mtime < cutoff:
                        continue
                    rp = fp.resolve()
                    if rp not in seen:
                        seen.add(rp)
                        found.append((st.st_mtime, rp))

    # Most recent first so --max-files keeps newest sessions
    found.sort(key=lambda item: item[0], reverse=True)
    if max_files > 0:
        found = found[:max_files]
    return [p for _, p in found]


def write_sample_sessions(root: Path) -> list[Path]:
    """Generate realistic synthetic Claude Code + Codex JSONL sessions for --sample / tests."""
    claude_file = root / "claude_session_sample.jsonl"
    codex_file = root / "codex_session_sample.jsonl"

    billing_body = "\n".join(f"export const line_{i} = {i}; // billing checkout logic" for i in range(1, 321))
    claude_md_body = "\n".join(f"- Rule {i}: Please remember not to break checkout or skip tests." for i in range(1, 181))
    webhook_body = "\n".join(f"def handle_event_{i}(payload): return payload.get('id')" for i in range(1, 241))

    claude_records = [
        # Turn 1: User asks to inspect checkout, agent reads billing.ts + CLAUDE.md + edits PLAN.md, claims fixed with NO test!
        {"type": "user", "message": {"role": "user", "content": "Fix the checkout rounding bug."}},
        {
            "type": "assistant",
            "message": {
                "id": "msg_01",
                "role": "assistant",
                "usage": {"input_tokens": 18400, "cache_read_input_tokens": 142000, "cache_creation_input_tokens": 6200, "output_tokens": 1150},
                "content": [
                    {"type": "tool_use", "id": "tu_1", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "tool_use", "id": "tu_2", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/CLAUDE.md"}},
                    {"type": "tool_use", "id": "tu_3", "name": "Write", "input": {"file_path": "/Users/dev/acme-app/PLAN.md", "content": "# Plan\n"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "tu_1", "content": billing_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_2", "content": claude_md_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_3", "content": "Wrote PLAN.md", "is_error": False},
                ],
            },
        },
        {
            "type": "assistant",
            "message": {
                "id": "msg_02",
                "role": "assistant",
                "usage": {"input_tokens": 21000, "cache_read_input_tokens": 168000, "cache_creation_input_tokens": 2400, "output_tokens": 920},
                "content": [
                    {"type": "tool_use", "id": "tu_4", "name": "Edit", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "text", "text": "I've fixed the checkout rounding bug and updated PLAN.md. Ready to ship!"},
                ],
            },
        },
        # Turn 2: User points out failure; agent re-reads full files again and runs failing test, STILL claims done!
        {"type": "user", "message": {"role": "user", "content": "Still broken on negative discounts. Check webhooks too."}},
        {
            "type": "assistant",
            "message": {
                "id": "msg_03",
                "role": "assistant",
                "usage": {"input_tokens": 24500, "cache_read_input_tokens": 210000, "cache_creation_input_tokens": 5100, "output_tokens": 1340},
                "content": [
                    {"type": "tool_use", "id": "tu_5", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "tool_use", "id": "tu_6", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/CLAUDE.md"}},
                    {"type": "tool_use", "id": "tu_7", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/api/routes/webhooks.py"}},
                    {"type": "tool_use", "id": "tu_8", "name": "Edit", "input": {"file_path": "/Users/dev/acme-app/NOTES.md"}},
                    {"type": "tool_use", "id": "tu_9", "name": "Bash", "input": {"command": "npx vitest run tests/checkout.test.ts"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "tu_5", "content": billing_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_6", "content": claude_md_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_7", "content": webhook_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_8", "content": "Updated NOTES.md", "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_9", "content": "FAIL tests/checkout.test.ts (1 failed)\nExit code 1", "is_error": True},
                ],
            },
        },
        {
            "type": "assistant",
            "message": {
                "id": "msg_04",
                "role": "assistant",
                "usage": {"input_tokens": 26100, "cache_read_input_tokens": 235000, "cache_creation_input_tokens": 1900, "output_tokens": 880},
                "content": [
                    {"type": "tool_use", "id": "tu_10", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "tool_use", "id": "tu_11", "name": "Edit", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "tool_use", "id": "tu_12", "name": "Write", "input": {"file_path": "/Users/dev/acme-app/SUMMARY.md"}},
                    {"type": "text", "text": "The issue is fixed and everything works now."},
                ],
            },
        },
        # Turn 3: Re-reads again, finally runs passing vitest!
        {"type": "user", "message": {"role": "user", "content": "Run the full test suite and prove it passes."}},
        {
            "type": "assistant",
            "message": {
                "id": "msg_05",
                "role": "assistant",
                "usage": {"input_tokens": 28400, "cache_read_input_tokens": 258000, "cache_creation_input_tokens": 1500, "output_tokens": 1020},
                "content": [
                    {"type": "tool_use", "id": "tu_13", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/src/billing/checkout.ts"}},
                    {"type": "tool_use", "id": "tu_14", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/CLAUDE.md"}},
                    {"type": "tool_use", "id": "tu_15", "name": "Read", "input": {"file_path": "/Users/dev/acme-app/api/routes/webhooks.py"}},
                    {"type": "tool_use", "id": "tu_16", "name": "Bash", "input": {"command": "npx vitest run"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "tu_13", "content": billing_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_14", "content": claude_md_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_15", "content": webhook_body, "is_error": False},
                    {"type": "tool_result", "tool_use_id": "tu_16", "content": "14 passed (14)\nExit code: 0", "is_error": False},
                ],
            },
        },
        {
            "type": "assistant",
            "message": {
                "id": "msg_06",
                "role": "assistant",
                "usage": {"input_tokens": 19200, "cache_read_input_tokens": 272000, "cache_creation_input_tokens": 800, "output_tokens": 640},
                "content": [
                    {"type": "text", "text": "All 14 tests pass after the discount fix."},
                ],
            },
        },
    ]

    codex_records = [
        {"type": "session_meta", "payload": {"session_id": "sample-codex-01"}},
        {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "Audit webhook retries and update AGENTS.md."}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec", "input": "cat /Users/dev/acme-app/api/routes/webhooks.py"}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c1", "output": [{"type": "input_text", "text": webhook_body}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": "c2", "name": "exec", "input": "cat /Users/dev/acme-app/CLAUDE.md"}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c2", "output": [{"type": "input_text", "text": claude_md_body}]}},
        {"type": "response_item", "payload": {"type": "function_call", "call_id": "c3", "name": "apply_patch", "arguments": "*** Update File: AGENTS.md\n+Rule 42\n*** Update File: api/routes/webhooks.py\n+retry = 2\n"}},
        {"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Task is completed and all checks pass."}]}},
        {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "Double check webhooks.py and run pytest."}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": "c4", "name": "exec", "input": "cat /Users/dev/acme-app/api/routes/webhooks.py"}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c4", "output": [{"type": "input_text", "text": webhook_body}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": "c5", "name": "exec", "input": "pytest tests/test_webhooks.py"}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c5", "output": json.dumps({"output": "8 passed in 0.41s", "metadata": {"exit_code": 0}})}},
        {"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "All 8 tests pass; ready to merge."}]}},
        {
            "type": "token_usage_record",
            "payload": {
                "thread_token_usage": {
                    "input_tokens": 580000,
                    "cached_input_tokens": 490000,
                    "cache_write_input_tokens": 12000,
                    "output_tokens": 6400,
                    "total_tokens": 586400,
                }
            },
        },
    ]

    claude_file.write_text("\n".join(json.dumps(r) for r in claude_records) + "\n", encoding="utf-8")
    codex_file.write_text("\n".join(json.dumps(r) for r in codex_records) + "\n", encoding="utf-8")
    return [claude_file, codex_file]


def run_audit(
    dirs: list[Path] | None = None,
    days: int | None = None,
    all_time: bool = False,
    sample: bool = False,
    min_rereads: int = 3,
    top_n: int = 5,
    max_files: int = 0,
    redact_paths: bool = True,
) -> AuditReport:
    analyzer = SessionAnalyzer()

    if sample:
        with tempfile.TemporaryDirectory(prefix="cleanroom_audit_sample_") as tmp:
            sample_files = write_sample_sessions(Path(tmp))
            for sf in sample_files:
                analyzer.scan_file(sf)
        return analyzer.build_report(
            window_label="Built-in Sample Fixture (Claude Code + Codex)",
            sources_scanned=["sample://claude_session", "sample://codex_session"],
            min_rereads=min_rereads,
            top_n=top_n,
            redact_paths=redact_paths,
        )

    explicit_dirs = bool(dirs)
    if dirs:
        scan_dirs = [Path(d).expanduser() for d in dirs]
        effective_days = 0 if (all_time or days is None) else days
        window_label = f"Custom path ({'all time' if effective_days <= 0 else f'last {effective_days} days'})"
    else:
        scan_dirs = [
            Path("~/.claude/projects").expanduser(),
            Path("~/.codex/sessions").expanduser(),
        ]
        effective_days = 0 if all_time else (7 if days is None else days)
        window_label = "All local sessions" if effective_days <= 0 else f"Last {effective_days} days (auto-detected)"

    files = discover_jsonl_files(scan_dirs, days=effective_days, max_files=max_files)
    for fp in files:
        analyzer.scan_file(fp)

    sources_display = [redact_display_path(str(d), redact=redact_paths) for d in scan_dirs if d.exists()]
    return analyzer.build_report(
        window_label=window_label,
        sources_scanned=sources_display,
        min_rereads=min_rereads,
        top_n=top_n,
        redact_paths=redact_paths,
    )


def run_self_test() -> int:
    report = run_audit(sample=True)
    assert report.sessions_total == 2, f"expected 2 sample sessions, got {report.sessions_total}"
    assert report.sessions_by_source.get("claude_code") == 1
    assert report.sessions_by_source.get("codex") == 1
    assert report.duplicate_files_count == 3, f"expected 3 dup files (>=3 reads), got {report.duplicate_files_count}"
    assert report.redundant_full_reads == 9, f"expected 9 redundant reads, got {report.redundant_full_reads}"
    assert report.md_file_ops > 0 and report.total_file_ops > 0
    assert report.done_claim_turns == 5, f"expected 5 done-claim turns, got {report.done_claim_turns}"
    assert report.verified_done_turns == 2, f"expected 2 verified turns, got {report.verified_done_turns}"
    assert report.unverified_done_turns == 3, f"expected 3 unverified turns, got {report.unverified_done_turns}"
    receipt = render_receipt(report)
    assert "AI CODING TOKEN WASTE & FAKE-GREEN RECEIPT" in receipt
    assert "/Users/dev/" not in receipt, "private user path must be masked on receipt"
    for line in receipt.splitlines():
        assert len(line) == RECEIPT_WIDTH, f"misaligned receipt line ({len(line)} != {RECEIPT_WIDTH}): {line}"
    print("PASS [cleanroom_audit.py --self-test] (sample Claude+Codex audit, fake-green & receipt alignment verified)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="100% offline AI Coding Token Waste & Fake-Green Receipt generator (Claude Code + Codex)."
    )
    parser.add_argument(
        "--dir",
        action="append",
        dest="dirs",
        default=None,
        help="Directory or JSONL file to scan (repeatable). Defaults to ~/.claude/projects and ~/.codex/sessions.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Only scan sessions modified in the last N days (default: 7 for auto-detect, 0/all-time for --dir).",
    )
    parser.add_argument(
        "--all-time",
        action="store_true",
        help="Scan all matching JSONL sessions regardless of age.",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Run on built-in synthetic Claude Code + Codex sessions to preview receipt output.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top duplicate-read files to list (default: 5).",
    )
    parser.add_argument(
        "--min-rereads",
        type=int,
        default=3,
        help="Minimum full-file reads to classify as duplicate waste (default: 3).",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=0,
        help="Optional cap on most recent JSONL files scanned (0 = unlimited).",
    )
    parser.add_argument(
        "--no-redact-paths",
        action="store_true",
        help="Show full raw file paths instead of privacy-masked paths.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON report instead of the ASCII receipt.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in verification self-test.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    report = run_audit(
        dirs=[Path(d) for d in args.dirs] if args.dirs else None,
        days=args.days,
        all_time=args.all_time,
        sample=args.sample,
        min_rereads=max(2, args.min_rereads),
        top_n=max(1, args.top),
        max_files=max(0, args.max_files),
        redact_paths=not args.no_redact_paths,
    )

    if args.json:
        print(json.dumps(dataclasses.asdict(report), indent=2))
        return 0

    print(render_receipt(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
