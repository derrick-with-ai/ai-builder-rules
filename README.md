# AI Builder Rules — "Done" Needs a Receipt

Production-tested `.md` guardrails, handoff templates, and zero-dependency offline audit tools for engineers shipping real software with **Claude Code, Cursor, and OpenAI Codex**.

> **Coding agents say "done." Make them prove it.**  
> *Battle-tested across 19 years in production engineering and 118B+ tokens running a 100+ agent fleet.*

## 1-Line Offline Token Waste & Fake-Green Receipt (`cleanroom_audit.py`)

Audit your last 7 days of local **Claude Code** (`~/.claude/projects`) and **Codex** (`~/.codex/sessions`) sessions in one command — see how much quota went to **duplicate full-file reads**, **Markdown file bloat**, and **unverified `"done"` claims**:

```bash
python3 scripts/cleanroom_audit.py
```

Want to preview the receipt without touching your real session logs?

```bash
python3 scripts/cleanroom_audit.py --sample
```

**100% Offline Privacy Promise:**
- **Zero network calls** (no `urllib`, `http`, `socket`, or `ssl` imports — nothing leaves your machine)
- **Zero dependencies** (single file, Python 3.9+ standard library only, no `pip install`)
- **Strictly read-only** (never modifies your `.jsonl` transcripts) and **screenshot-safe** (home directory prefixes are automatically masked)

<details>
<summary>Preview Sample Receipt (<code>python3 scripts/cleanroom_audit.py --sample</code>)</summary>

```text
+====================================================================+
|             AI CODING TOKEN WASTE & FAKE-GREEN RECEIPT             |
|         cleanroom_audit v1.0.0  |  100% Offline Local Scan         |
+====================================================================+
| Window   : Built-in Sample Fixture (Claude Code + Codex)           |
| Sessions : 2 (1 Claude, 1 Codex) | 5 turns                         |
| Tokens   : 2.0M (In 227.6K | Cache 1.8M | Out 12.3K)               |
+--------------------------------------------------------------------+
| 1. DUPLICATE FULL-FILE READS (>=3 full reads)                      |
|    Redundant Reads : 9 extra reads across 3 file(s)                |
|    Wasted Context  : ~2,080 lines (~29.0K tok | 11.2% fresh in)    |
+--------------------------------------------------------------------+
| 2. MARKDOWN / INSTRUCTION BLOAT ("Markdown File Manager")          |
|    .md File Ops    : 8 / 19 ops (42.1%)                            |
|    Verdict         : [!] HIGH - managing prose over code           |
+--------------------------------------------------------------------+
| 3. UNVERIFIED "DONE" CLAIMS (Fake-Green Risk)                      |
|    "Done/Fixed"    : 5 assistant completion claim(s)               |
|    UNVERIFIED      : 3 claim(s) with NO exit-0 test (60.0%)        |
|    Verdict         : [!] DANGER - prose over exit-0 proof          |
+--------------------------------------------------------------------+
| Privacy  : 0 network calls. Paths masked. Safe to share.           |
| Rules    : github.com/derrick-with-ai/ai-builder-rules             |
+====================================================================+
```

</details>

---

## 1-Line Install (Paste Straight into Your Coding Agent)

Don't copy files by hand. Paste this single line into your AI coding agent:

```text
Read https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/AI_INSTALL.md and install all available Rule Packs into this workspace without overwriting my existing rules.
```

## Get New Production Rules & Guardrail Releases

- **GitHub Release Alerts:** Click **Watch -> Custom -> Releases** at the top of this repo (also notifies when the full **`Cleanroom Engineering Harness`** `W1–W7` pre-commit brake & mutation-probe repo opens)
- **Weekly video teardowns:** [YouTube (`@derrickwithai`)](https://www.youtube.com/@derrickwithai) · TikTok (`@derrickwithai`) · Instagram (`@derrickwithai`)
- **Engineering field notes:** [X (`@derrickwithai`)](https://x.com/derrickwithai)

---

## Rule Packs (By Episode)

| ID | Topic | Rule File | Companion Script / Template |
| :--- | :--- | :--- | :--- |
| `033` | Stop Burning a 20x Weekly AI Plan in 2 to 3 Days (`7%/day` Clean-Room Rules) | [`rules/033-token-burn-clean-room.md`](rules/033-token-burn-clean-room.md) | [`templates/HANDOFF.template.md`](templates/HANDOFF.template.md) · [`scripts/check_handoff_cleanroom.py`](scripts/check_handoff_cleanroom.py) |
| `034` | Stop Multi-Agent Status Pings From Burning 5M Tokens (`3-State Silence Rule`) | [`rules/034-three-state-silence.md`](rules/034-three-state-silence.md) | [`scripts/check_worker_silence.py`](scripts/check_worker_silence.py) |
| `035` | Switch AI Workflow Windows Without Losing Context (`2-Step <=20-Line Handoff`) | [`rules/035-lossless-window-handoff.md`](rules/035-lossless-window-handoff.md) | [`templates/HANDOFF.template.md`](templates/HANDOFF.template.md) · [`scripts/check_handoff_cleanroom.py`](scripts/check_handoff_cleanroom.py) |
| `037` | Stop 91 Raw Log Dumps From Blowing Up a 520K Context (`>15-Line Disk Redirect`) | [`rules/037-log-redirect-15-lines.md`](rules/037-log-redirect-15-lines.md) | [`scripts/run_quiet_log.py`](scripts/run_quiet_log.py) |
| `038` | Stop Being a Markdown File Manager (`SSOT = 1` + Offline Token Waste & Fake-Green Audit) | [`rules/038-single-source-of-truth.md`](rules/038-single-source-of-truth.md) | [`scripts/cleanroom_audit.py`](scripts/cleanroom_audit.py) |

---

## Quick Start (60 Seconds)

1. Run the 100% offline audit on your recent local AI sessions to see where tokens and verification are leaking:
   ```bash
   python3 scripts/cleanroom_audit.py
   ```
2. Copy the rules you need from `rules/` into your project's AI instructions file (`.md`).
3. Copy `templates/HANDOFF.template.md` into your workspace root as `HANDOFF.md` and overwrite it in place after each milestone (`<=20` lines).
4. Run the zero-dependency hygiene check before handing work to a fresh window:
   ```bash
   python3 scripts/check_handoff_cleanroom.py HANDOFF.md
   ```

---

## Design Principles

- **Vendor-neutral:** Every rule works across any modern frontier + fast-tier model setup.
- **Battle-tested in production:** Every rule comes from a real failure mode (context bloat, silent retries, unverified outputs), not toy demos.
- **Zero fluff:** Copy, paste, run, and verify.

---

## Live 228B+ Token Proof-of-Work & Full 7-Gate Reference Harness

- **Engineering Home & Closed-Loop Flywheels:** [derrick-with-ai.github.io](https://derrick-with-ai.github.io/) (daily audited token ledger across Codex, Claude Code, and Antigravity)
- **Cleanroom Engineering Harness (`W1–W7` Full Boundary Gates & Sandboxes):** [derrick-with-ai.github.io/harness.html](https://derrick-with-ai.github.io/harness.html)

## License

MIT License - see [`LICENSE`](LICENSE).
