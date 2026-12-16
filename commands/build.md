---
description: "Implement one bounded change with tests (a coder on its own worktree)"
---

Implement: $ARGUMENTS

Read the relevant code and `git status` first. Create a worktree with `wt-new.sh`, write a brief (owned paths, acceptance commands) and launch ONE coder. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN. Then have the integrator merge it, or, if it is a single branch and the tests pass, report the branch and the one fast-forward command. Do not push.
