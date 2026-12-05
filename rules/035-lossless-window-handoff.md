# Rule Pack 035: 2-Step Lossless Window Handoff (`<=20`-Line `HANDOFF.md`)

**Problem:** Dragging one marathon AI chat past its memory limit forces repeated auto-compactions (e.g., 30 compactions in a single bloated session), silently eroding early constraints and file paths. Asking a brand-new window to read the old chat transcript is just as costly—it re-bills tens of thousands of lines of dead logs and old errors on turn 1.

**Core Fix:** Never feed old chat history into a fresh window. Switch windows cleanly in **2 steps** using one overwrite-only `HANDOFF.md` file capped at `20` lines.

---

## Copy-Paste Block (Add Directly to Your Project `.md` Rules File)

```markdown
## 2-Step Lossless Window Handoff
1. **Before Closing / Switching Windows (Overwrite in Place, `<=20` lines):** Instruct the current AI to overwrite `HANDOFF.md` in the project root with **only 3 items**:
   - **Current Status:** What is done and verified right now.
   - **Key File Paths:** Exact paths to active code, configs, or outputs.
   - **Single Next Step:** The one concrete action the next window should execute first.
   Overwrite stale history in place—never append.
2. **In the Fresh Window (Read Only `HANDOFF.md`):** Open a clean chat and instruct it: *"Read `HANDOFF.md` only. Never open, search, or scan old chat transcripts."*
```

---

## Companion Template & Hygiene Script

- Template: [`templates/HANDOFF.template.md`](../templates/HANDOFF.template.md)
- Zero-dependency checker (`<=20` lines, rejects raw JSONL/transcript dumps):

```bash
python3 scripts/check_handoff_cleanroom.py HANDOFF.md
```

---

## Expected Impact

- Eliminates context degradation from repeated auto-compactions.
- Cuts fresh-window startup token burn to near zero while letting turn 1 pick up the exact next step immediately.
