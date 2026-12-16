---
description: "Deliver a larger goal with several coders on separate git worktrees, then one integrator merges and verifies"
---

Deliver with parallel agents: $ARGUMENTS

1. Load skill `parallel-agents`.
2. Map the codebase (read-only). Run `git status --short`: worktrees start from the last commit, so uncommitted changes are invisible to them. If the task depends on them, ask the user to commit or stash first.
3. Split the goal into independent modules with disjoint file ownership and interface contracts (use `architect` if non-trivial).
4. For each module: `wt-new.sh <task>`, brief in `.scratch/briefs/`, ledger launch. Launch all coders in ONE turn (up to 4 coders; more are queued). Record them in `PLAN.md`.
5. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN.
6. Launch `integrator` (merges every branch into `agent/integration-<goal>`, tests). Barrier.
7. Launch `reviewer` and `tester` on the integration branch in parallel. Barrier. Fix blocking findings in a new wave.
8. Report. Never push. The user's branch changes only after approval, as a fast-forward.

If modules share files or are tightly coupled, say so and give them to one coder instead.
