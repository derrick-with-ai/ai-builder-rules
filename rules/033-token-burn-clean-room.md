# Rule Pack 033: Clean-Room Token Discipline (`7%/day` Quota Rules)

**Problem:** Heavy builders often burn through a 20x weekly AI plan in 2 to 3 days - not because the workload is too big, but because hidden context leaks multiply token cost on every reply.

**Core Fix:** Split model roles (keep your flagship model for planning and coordination; move heavy coding and drafting to cheaper models) and enforce strict clean-room window hygiene.

---

## Copy-Paste Block (Add Directly to Your Project `.md` Rules File)

```markdown
## Clean-Room Token Discipline
1. **Overwrite-Only Handoff (`<=20` lines):** Start every fresh window by reading `HANDOFF.md` only (current state, artifact paths, exact next step). Never paste old chat logs or scan full historical transcripts.
2. **Incremental Log Reads Only:** When reading append-only logs, queues, or cross-window messages, read only new lines after the last offset, never from line 1.
3. **File-First Verbose Output (`<=15` lines stdout):** Redirect long build logs, test dumps, and web page snapshots to local files and filter with targeted queries. Keep terminal and chat replies under 15 lines.
4. **One Task Per Window & Multi-Model Routing:** Keep your flagship model for planning, architecture, and final review; route routine coding, drafting, and batch checks to lower-cost models. Reset or open a fresh window when switching topics, and never let sub-tasks send filler status pings ("received", "working on it").
```

---

## Expected Impact

- Eliminates quadratic context re-reading across long multi-turn sessions.
- Preserves flagship quota for high-leverage architectural decisions.
- In production testing across heavy daily coding and publishing pipelines, daily consumption dropped to ~7% of a weekly limit, allowing a 5x plan to cover the exact same workload.
