# Rule Pack 034: The 3-State Multi-Agent Silence Rule

**Problem:** In multi-window or multi-agent AI workflows, polite status pings (`"Got it"`, `"Task started"`, `"Still running"`, or even `"No need to reply"`) are silent quota killers. Every incoming message wakes the coordinator session and forces a full re-read of its entire conversation context (e.g., `42 wakeups x 120,000 tokens = 5,000,000 tokens` burned in a single day, with roughly half wasted on zero-progress chatter).

**Core Fix:** Treat AI sessions as metered state transitions, never as a human group chat. Mute intermediate chatter and allow worker sessions to message the coordinator only on **three terminal/actionable states**.

---

## Copy-Paste Block (Add Directly to Your Project `.md` Rules File)

```markdown
## 3-State Multi-Agent Silence Discipline
1. **Speak Only on 3 States:** Worker sessions and sub-agents may wake the coordinator ONLY when:
   - **Done:** Final verified output is ready (report <=15 lines with exact artifact paths).
   - **Blocked:** A genuine ambiguity or permission gate requires a human/coordinator decision.
   - **Failed:** A hard error occurred after local verification (report exact error and failing step).
2. **Zero Polite Status Pings:** Never send `"Got it"`, `"Acknowledged"`, `"Task started"`, `"Still running"`, or `"Working on it"`. Write intermediate progress quietly to a local scratch/status file instead.
3. **Never Reply "No Need to Reply":** Do not send courtesy acknowledgments back to an idle worker—every message wakes the recipient for another full-context billable turn and risks a bounce-back wakeup.
4. **Direct Peer-to-Peer Handoff:** When Worker A's output feeds Worker B, pass the file path directly between peers instead of routing status chatter through the main coordinator window.
```

---

## Companion Hygiene Script

Run [`scripts/check_worker_silence.py`](../scripts/check_worker_silence.py) on any cross-agent message log (`.jsonl` or `.txt`) to flag non-terminal status chatter before it drains your quota:

```bash
python3 scripts/check_worker_silence.py --self-test
python3 scripts/check_worker_silence.py path/to/agent_messages.jsonl
```

---

## Expected Impact

- Cuts multi-agent coordinator wakeups by ~50%+ on batch workflows.
- Eliminates double-billed `"No need to reply"` ping-pong loops.
- Keeps the coordinator window lean so context stays focused on planning and final verification.
