---
description: "Parallel review panel: correctness, security and behaviour on the current diff"
---

Run a review panel on the current changes. Focus: $ARGUMENTS

Status:
!`git status --short`

Diff stat:
!`git --no-pager diff HEAD --stat | tail -n 40`

Launch `reviewer` (correctness, maintainability), `security-tester` (security of the changed code; active testing only after scope confirmation) and `tester` (run tests, probe edge cases) together in ONE turn, each with a different lens. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN. Then give ONE deduplicated list of findings ranked by severity with `path:line`, which lens found each, and a ship / fix-first verdict.
