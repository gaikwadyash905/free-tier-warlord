---
description: "Run a full parallel multi-agent team (design -> parallel coders -> integrator -> parallel verify)."
---

Teamwork on: $ARGUMENTS

Execute the full Warlord pipeline without asking for permission to parallelize:
1. Decompose into disjoint work packages (respecting the 6-agent / 4-coder NIM concurrency cap).
2. Create isolated worktrees with `bash ~/.config/opencode/scripts/wt-new.sh <task>` and register each agent in `python3 ~/.config/opencode/scripts/ledger.py`.
3. Write concise briefs to `.scratch/briefs/<id>.md` and launch all independent agents in ONE turn.
4. Wait on the ledger barrier (`ledger.py barrier`) until every launched agent reports `STATUS:`.
5. Run `integrator` in `wt-new.sh --integration <goal>`, then `reviewer` + `tester` in parallel, and present the fast-forward command (`git merge --ff-only agent/integration-<goal>`).
