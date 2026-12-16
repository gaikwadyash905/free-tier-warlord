---
description: "Show which agents are running, which have finished, and whether the barrier is open"
---

Show the orchestration state.

Ledger:
!`python3 ~/.config/opencode/scripts/ledger.py status 2>&1 | head -n 40`

Barrier:
!`python3 ~/.config/opencode/scripts/ledger.py barrier 2>&1 | head -n 5`

Worktrees and agent branches:
!`git worktree list 2>/dev/null | head -n 15`
!`git branch --list 'agent/*' -vv 2>/dev/null | head -n 15`

Summarise in 5 lines: running agents, finished ones, anything failed or blocked, and the next action. Do not launch or change anything.
