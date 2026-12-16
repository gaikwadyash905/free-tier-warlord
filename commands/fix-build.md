---
description: "Fix a failing build, type check, lint or test run one error at a time"
---

Fix the build: $ARGUMENTS

Load the `build-fix` skill. If no command was given, find the project's build or test command first. Launch ONE coder on its own worktree with the failing command as the acceptance test. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN. Report the branch and what was fixed. Do not push.
