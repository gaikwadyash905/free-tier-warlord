---
description: "Best-of-two: two coders implement the same task on separate worktrees, keep the better one"
---

Race two implementations of: $ARGUMENTS

Load the `parallel-agents` skill. Write or confirm the acceptance tests first. Create worktrees for `<task>-a` and `<task>-b`, launch two coders from DIFFERENT model families (e.g. `coder-a` and `coder-d`) with the same spec and different suggested approaches, in one turn. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN. Compare tests passing, diff size, complexity and a `reviewer` opinion; keep the better one (or have the integrator cherry-pick the best parts), report why, and leave the user's branch untouched.
