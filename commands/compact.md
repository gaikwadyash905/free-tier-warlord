---
description: "Compact session context into a clean handoff in CONTEXT.md, PLAN.md, and local memory."
---

Compact this session's state: $ARGUMENTS

Follow Hermes-style durable handoff discipline:
1. Summarize completed work, verified file paths, active branches/worktrees, and exact test results observed so far.
2. Save any durable project conventions, gotchas, or architectural decisions to `CONTEXT.md` (keep under ~60 lines) and/or `python3 ~/.config/opencode/scripts/memory.py add` (no secrets or PII).
3. Update `PLAN.md` (`# Milestones`, `# Who's working on what`, `# Next`) so a fresh session can resume immediately without re-reading old history.
4. Output a crisp 5-line handoff summary the user can paste into a new session if needed.
