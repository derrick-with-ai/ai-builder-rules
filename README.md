# AI Builder Rules — "Done" Needs a Receipt

> **On mobile right now?** Star this repository so it's waiting on your workstation tomorrow—or inspect the full 7-gate runtime enforcement specification at **[derrick-with-ai.github.io/harness.html](https://derrick-with-ai.github.io/harness.html)**.

Production-tested `.md` boundary contracts, `<= 20`-line handoff templates, and zero-dependency offline audit tools for engineers shipping real software with **Claude Code, Cursor, OpenAI Codex CLI, and Antigravity**.

> **Prompts are suggestions. Put deterministic physics around your coding agents.**  
> *Distilled from 19 years shipping production distributed systems and **[250B+ audited agent tokens](https://derrick-with-ai.github.io/)** running a 100+ agent fleet across three closed-loop production flywheels.*

---

## 10-Second Inspect-Then-Run Token Waste & Fake-Green X-Ray (`cleanroom_audit.py`)

**`Zero outbound network calls (no urllib/http/socket)` · `Zero pip dependencies` · `Strictly read-only`**

Download, inspect if desired, and audit your last 7 days of local **Claude Code** (`~/.claude/projects`) and **Codex** (`~/.codex/sessions`) transcripts—quantifying **duplicate full-file reads**, **Markdown instruction bloat**, and **unverified `"done"` claims**:

```bash
curl -fsSLO https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/scripts/cleanroom_audit.py
python3 cleanroom_audit.py
```

Preview the receipt immediately on built-in synthetic fixtures without reading your real session logs:

```bash
python3 cleanroom_audit.py --sample
```

**100% Offline Security Guarantee:**
- **Zero network calls** (no `urllib`, `http`, `socket`, or `ssl` imports—nothing leaves your machine)
- **Zero dependencies** (single file, Python 3.9+ standard library only, zero `pip install`)
- **Strictly read-only** (never modifies your repo or `.jsonl` transcripts) and **screenshot-safe** (home directory prefixes are automatically masked)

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
| Harness  : derrick-with-ai.github.io/harness.html                  |
+====================================================================+
```

</details>

---

## 1-Line Starter Rules Install (Paste Into Your Coding Agent)

```text
Read https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/AI_INSTALL.md and install all available Rule Packs into this workspace without overwriting my existing rules.
```

## Get New Production Rules & Guardrail Releases

- **GitHub Release Alerts:** Click **Watch -> Custom -> Releases** at the top of this repo
- **Video teardowns & failure postmortems:** [YouTube (`@derrickwithai`)](https://www.youtube.com/@derrickwithai) · [TikTok (`@derrickwithai`)](https://www.tiktok.com/@derrickwithai)
- **Daily engineering field notes:** [X (`@derrickwithai`)](https://x.com/derrickwithai)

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

## Live 250B+ Token Proof-of-Work & Full 7-Gate Runtime Harness (`v1.2`)

- **Engineering Home & Live 250B+ Token Ledger:** **[derrick-with-ai.github.io](https://derrick-with-ai.github.io/)** (synced every 15 minutes across OpenAI Codex, Claude Code, and Google Antigravity)
- **Cleanroom Engineering Harness (`v1.2` — `$199/yr` Founding Annual Pass, L&D Expensable):** **[derrick-with-ai.github.io/harness.html](https://derrick-with-ai.github.io/harness.html)**  
  Home-isolated `~/.cleanroom-os` runtime hooks (`.git/info/exclude`, zero company Git pollution), anti-reward-hacking test-diff lock + `< 3s` shadow-workspace diff mutation probe + tamper-evident `.cleanroom/receipt.json`, 1-command stateless cross-model blind diff review (`Claude writes -> fresh Codex audits`), and 5 reproducible failure sandboxes.

## License

MIT License - see [`LICENSE`](LICENSE).
