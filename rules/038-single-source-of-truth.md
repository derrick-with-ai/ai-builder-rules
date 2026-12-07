# Rule Pack 038: Single Source of Truth (Stop Being a Markdown File Manager)

**Problem:** Teams fighting AI coding drift often react by stacking more `.md` rule files (`CLAUDE.md`, `AGENTS.md`, `PLAN.md`, `NOTES.md`, `SUMMARY.md`). Instead of shipping code, you become a full-time Markdown file manager: your agent burns 30%+ of its file operations reading and rewriting prose, re-reads the same full files over and over, silently ignores prose rules once context fills up, and still declares `"fixed"` or `"all tests pass"` without running an exit-`0` verification command.

**Core Fix:** Enforce **Single Source of Truth (`SSOT = 1`)** across instructions and state, move repeated constraints out of prose into executable scripts or runtime hooks, and reject any `"done"` claim that is not backed by an exit-`0` verification run.

---

## Copy-Paste Block (Add Directly to Your Project `.md` Rules File)

```markdown
## Single Source of Truth & Verified Done Discipline
1. **Single Source of Truth (`SSOT = 1`):** Keep exactly one canonical file per rule set or live state. Never duplicate active rules or status across `PLAN.md`, `NOTES.md`, `SUMMARY.md`, and parallel instruction docs; overwrite one `<=20`-line `HANDOFF.md` in place and delete stale prose.
2. **Prompts Beg. Scripts & Hooks Block:** If you have to repeat a guardrail to your coding agent more than twice, stop adding paragraphs to `.md` files. Replace the prose with a deterministic script, pre-commit check, or runtime hook that exits non-zero on violation.
3. **No Exit-0 Proof, Not Done:** Reject any `"fixed"`, `"done"`, `"resolved"`, or `"all tests pass"` claim unless the same turn ran a real test or verification command that exited `0` (no unverified prose claims, no skipped-test fake greens).
4. **Weekly Offline Receipt Check:** Run `python3 scripts/cleanroom_audit.py` locally to measure duplicate full-file reads, `.md` file-op share, and unverified `"done"` claims before context bloat quietly drains your weekly quota.
```

---

## Companion Offline Audit Tool (Zero Dependencies, Zero Network)

Measure your actual token waste, Markdown bloat, and fake-green `"done"` claims in 10 seconds with [`scripts/cleanroom_audit.py`](../scripts/cleanroom_audit.py):

```bash
# 1-line scan of your last 7 days (Claude Code ~/.claude/projects + Codex ~/.codex/sessions)
python3 scripts/cleanroom_audit.py

# Preview the receipt format on built-in sample data (touches no local logs)
python3 scripts/cleanroom_audit.py --sample

# Scan all local sessions or output JSON
python3 scripts/cleanroom_audit.py --all-time
python3 scripts/cleanroom_audit.py --dir ./my-sessions --json

# Run built-in self-test
python3 scripts/cleanroom_audit.py --self-test
```

**100% Offline & Privacy Guarantee:**
- **Zero third-party dependencies:** Python 3.9+ standard library only (`no pip install`).
- **Zero network calls:** No networking imports (`urllib`, `http`, `socket`, `ssl`). Nothing ever leaves your machine.
- **Strictly read-only:** Never modifies or deletes your local `.jsonl` session transcripts.
- **Screenshot-safe output:** Masks home directory prefixes (`/Users/<name>/`, `/home/<name>/`) into short relative tails before printing the receipt.

---

## Expected Impact

- Exposes hidden quota leaks (duplicate full-file reads, `.md` churn, and unverified `"done"` claims) with hard local numbers instead of guesswork.
- Stops instruction bloat from turning your coding repo into an unmaintained wiki.
- Shifts verification from polite prompt compliance to deterministic exit-`0` receipts.
