---
description: "Integrate agent/* branches with the integrator: merge, test, review, report (never pushes)"
---

Integrate agent branches. Notes: $ARGUMENTS

Worktrees:
!`git worktree list`

Agent branches:
!`git branch --list 'agent/*' -vv`

Ledger:
!`python3 ~/.config/opencode/scripts/ledger.py status 2>&1 | head -n 30`

Current branch:
!`git branch --show-current`

Follow the `parallel-agents` skill. If any ledger entry is still running, wait (end your turn). Otherwise create the integration worktree (`wt-new.sh --integration <goal>`) and launch ONE `integrator` with the finished branches and acceptance commands; barrier; then `reviewer` + `tester` in parallel; then report. Only offer a fast-forward of the user's branch after approval. Do not push, force, prune or delete unmerged branches.
