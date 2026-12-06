# Rule Pack 037: Clean-Room Log Redirect (`>15` Lines -> Disk, `<=10` Lines -> Chat)

**Problem:** In a single short-video production session, dumping raw build logs and full web pages straight into chat **91 times** burned **44 million tokens** and blew one AI chat window up to **520K context**. Every time you send the next message, the AI re-reads all that dead noise from top to bottom—burning quota re-reading old logs instead of doing real work.

**Core Fix:** Keep raw logs on disk, never in context. Redirect any command output or web capture over **15 lines** straight to a temp file under `.logs/`, and return only a **10-line** summary in chat.

---

## Copy-Paste Block (Add Directly to Your Project `.md` Rules File)

```markdown
## Clean-Room Log Rule (Keep Raw Logs on Disk)
1. **15-Line Redirect Cap:** Any build log, test output, or full web page capture over `15` lines MUST be saved directly to `.logs/` (or a temp file on disk)—never pasted raw into chat.
2. **10-Line Chat Summary:** Return only a `<=10`-line conclusion in chat (pass/fail status, exit code, key error line if any, and the exact log file path).
3. **Line-Range Inspection Only:** When debugging a failure, inspect only the specific line range needed inside the saved log file instead of dumping the whole file.
```

---

## Zero-Dependency Wrapper Script

Wrap any noisy build, test, or lint command with [`scripts/run_quiet_log.py`](../scripts/run_quiet_log.py):

```bash
python3 scripts/run_quiet_log.py --tag build -- npm run build
```

- Output `<= 15` lines: prints directly to terminal as-is.
- Output `> 15` lines: saves full output to `.logs/<tag>-<timestamp>.log` and prints a `<= 10`-line summary (status, exit code, line count, log path, and tail snippet).

---

## Expected Impact

- Prevents 500K+ context blowups caused by repeated raw log dumps.
- Eliminates silent re-reading charges on every subsequent turn in long coding or automation sessions.
