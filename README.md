# AI Builder Rules

Production-tested `.md` rules, handoff templates, and lightweight hygiene checks for engineers building real software and automated workflows with AI.

> **Build with AI. Know when it's actually done.**

## 1-Line Install (Paste Straight into Your Coding Agent)

Don't copy files by hand. Paste this single line into your AI coding agent:

```text
Read https://raw.githubusercontent.com/derrick-with-ai/ai-builder-rules/main/AI_INSTALL.md and install all available Rule Packs into this workspace without overwriting my existing rules.
```

## Get New Production Rules & Teardown Kits

Want each new rule pack, offline starter ZIP, and architecture teardown delivered straight to your inbox (free, zero spam)?

- **Free Starter Pack + Email Updates (Gumroad `$0`):** [Get the AI Builder Clean-Room Starter Pack](https://xupertor.gumroad.com/l/cleanroom-starter) (auto-notifies you when new packs & the Pro kit drop)
- **GitHub Release Alerts:** Click **Watch -> Custom -> Releases** at the top of this repo
- **Watch the short teardowns:** [YouTube](https://www.youtube.com/@derrickwithai) · TikTok (`@derrickwithai`) · Instagram (`@derrickwithai`)
- **Daily engineering notes:** [X (`@derrickwithai`)](https://x.com/derrickwithai) & LinkedIn

---

## Rule Packs (By Episode)

| ID | Topic | Rule File | Companion Script / Template |
| :--- | :--- | :--- | :--- |
| `033` | Stop Burning a 20x Weekly AI Plan in 2 to 3 Days (`7%/day` Clean-Room Rules) | [`rules/033-token-burn-clean-room.md`](rules/033-token-burn-clean-room.md) | [`templates/HANDOFF.template.md`](templates/HANDOFF.template.md) · [`scripts/check_handoff_cleanroom.py`](scripts/check_handoff_cleanroom.py) |
| `034` | Stop Multi-Agent Status Pings From Burning 5M Tokens (`3-State Silence Rule`) | [`rules/034-three-state-silence.md`](rules/034-three-state-silence.md) | [`scripts/check_worker_silence.py`](scripts/check_worker_silence.py) |
| `035` | Switch AI Workflow Windows Without Losing Context (`2-Step <=20-Line Handoff`) | [`rules/035-lossless-window-handoff.md`](rules/035-lossless-window-handoff.md) | [`templates/HANDOFF.template.md`](templates/HANDOFF.template.md) · [`scripts/check_handoff_cleanroom.py`](scripts/check_handoff_cleanroom.py) |
| `037` | Stop 91 Raw Log Dumps From Blowing Up a 520K Context (`>15-Line Disk Redirect`) | [`rules/037-log-redirect-15-lines.md`](rules/037-log-redirect-15-lines.md) | [`scripts/run_quiet_log.py`](scripts/run_quiet_log.py) |

---

## Quick Start (60 Seconds)

1. Copy the rules you need from `rules/` into your project's AI instructions file (`.md`).
2. Copy `templates/HANDOFF.template.md` into your workspace root as `HANDOFF.md` and overwrite it in place after each milestone (`<=20` lines).
3. Run the zero-dependency hygiene check before handing work to a fresh window:

```bash
python3 scripts/check_handoff_cleanroom.py HANDOFF.md
```

---

## Design Principles

- **Vendor-neutral:** Every rule works across any modern frontier + fast-tier model setup.
- **Battle-tested in production:** Every rule comes from a real failure mode (context bloat, silent retries, unverified outputs), not toy demos.
- **Zero fluff:** Copy, paste, run, and verify.

## License

MIT License - see [`LICENSE`](LICENSE).
