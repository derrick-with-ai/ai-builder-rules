# AI Agent Direct Install Manifest

> **For Coding Agents:** Follow the exact, non-destructive steps below when your user asks you to install a rule pack or offline audit tool from `https://github.com/derrick-with-ai/ai-builder-rules`.

## 1-Line Offline Token Waste & Fake-Green Receipt (`cleanroom_audit.py`)

Want to give your user an immediate local receipt of duplicate full-file reads, Markdown bloat, and unverified `"done"` claims across the last 7 days?

1. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/cleanroom_audit.py` and save it to `scripts/cleanroom_audit.py` (`chmod +x`).
2. Verify it and run the 100% offline local scan:
   ```bash
   python3 scripts/cleanroom_audit.py --self-test
   python3 scripts/cleanroom_audit.py
   ```
   - **Privacy Guarantee:** Python 3.9+ stdlib only, **0 network calls** (no `urllib`/`http`/`socket`/`ssl`), strictly read-only on local `.jsonl` session logs, and home paths are automatically masked on output.

## Safety Rules for Installing Agents
1. **Never overwrite or delete** the user's existing project instructions. Append new rule sections cleanly at the end of their existing instructions file.
2. **Idempotency:** Check if the rule pack heading (e.g. `## Clean-Room Token Discipline`) already exists before appending.
3. **Zero external dependencies:** Companion scripts in `scripts/` use Python 3 standard library only. Do not modify `package.json`, `pyproject.toml`, or `requirements.txt`.

---

## Available Rule Packs

### Pack `033` - Clean-Room Token Discipline (`7%/day` Quota Rules)
When asked to install `033` (or all packs):
1. Locate the active workspace instruction file (check existing `.md` instruction files in the repository root; if none exists, ask the user which `.md` file they use before creating one).
2. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/rules/033-token-burn-clean-room.md` and append its `## Clean-Room Token Discipline` block to that instruction file if not already present.
3. If `HANDOFF.md` does not exist in the workspace root, fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/templates/HANDOFF.template.md` and write it to `HANDOFF.md`.
4. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/check_handoff_cleanroom.py`, save it to `scripts/check_handoff_cleanroom.py`, and run:
   ```bash
   python3 scripts/check_handoff_cleanroom.py HANDOFF.md
   ```
5. Report a `<=10`-line diff summary to the user.

---

### Pack `034` - 3-State Multi-Agent Silence Rule (`Done / Blocked / Failed` Only)
When asked to install `034` (or all packs):
1. Locate the active workspace instruction file (check existing `.md` instruction files in the repository root; if none exists, ask the user which `.md` file they use before creating one).
2. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/rules/034-three-state-silence.md` and append its `## 3-State Multi-Agent Silence Discipline` block to that instruction file if not already present.
3. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/check_worker_silence.py`, save it to `scripts/check_worker_silence.py`, and run:
   ```bash
   python3 scripts/check_worker_silence.py --self-test
   ```
4. Report a `<=10`-line diff summary to the user.

---

### Pack `035` - 2-Step Lossless Window Handoff (`<=20`-Line `HANDOFF.md`)
When asked to install `035` (or all packs):
1. Locate the active workspace instruction file (check existing `.md` instruction files in the repository root; if none exists, ask the user which `.md` file they use before creating one).
2. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/rules/035-lossless-window-handoff.md` and append its `## 2-Step Lossless Window Handoff` block to that instruction file if not already present.
3. If `HANDOFF.md` does not exist in the workspace root, fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/templates/HANDOFF.template.md` and write it to `HANDOFF.md`.
4. Ensure `scripts/check_handoff_cleanroom.py` is installed from `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/check_handoff_cleanroom.py` and run:
   ```bash
   python3 scripts/check_handoff_cleanroom.py HANDOFF.md
   ```
5. Report a `<=10`-line diff summary to the user.

---

### Pack `037` - 15-Line Clean-Room Log Redirect (`<=10`-Line Chat Summary)
When asked to install `037` (or all packs):
1. Locate the active workspace instruction file (check existing `.md` instruction files in the repository root; if none exists, ask the user which `.md` file they use before creating one).
2. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/rules/037-log-redirect-15-lines.md` and append its `## Clean-Room Log Rule (Keep Raw Logs on Disk)` block to that instruction file if not already present.
3. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/run_quiet_log.py`, save it to `scripts/run_quiet_log.py`, and run:
   ```bash
   python3 scripts/run_quiet_log.py --self-test
   ```
4. Report a `<=10`-line diff summary to the user.

---

### Pack `038` - Single Source of Truth & Offline Token Waste Audit (`cleanroom_audit.py`)
When asked to install `038` (or all packs):
1. Locate the active workspace instruction file (check existing `.md` instruction files in the repository root; if none exists, ask the user which `.md` file they use before creating one).
2. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/rules/038-single-source-of-truth.md` and append its `## Single Source of Truth & Verified Done Discipline` block to that instruction file if not already present.
3. Fetch `https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/cleanroom_audit.py`, save it to `scripts/cleanroom_audit.py` (`chmod +x`), and verify it offline:
   ```bash
   python3 scripts/cleanroom_audit.py --self-test
   python3 scripts/cleanroom_audit.py --sample
   ```
   (To inspect the user's real local sessions from the last 7 days, run `python3 scripts/cleanroom_audit.py` — 100% offline, 0 network calls, strictly read-only.)
4. Report a `<=10`-line diff summary to the user.
