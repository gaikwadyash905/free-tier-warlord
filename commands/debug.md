---
description: "Systematic root-cause debugging (reproduce, isolate, fix, regression test)"
---

Debug: $ARGUMENTS

Load the `debugging` skill and follow it: reproduce first, minimise, form and test hypotheses (bisect if needed). Where useful, launch 2 or 3 `researcher`/`tester` agents in parallel on different hypotheses. Fix the root cause through one coder (own worktree) with a regression test, then `tester`. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN. Report the cause, the fix and the evidence.
