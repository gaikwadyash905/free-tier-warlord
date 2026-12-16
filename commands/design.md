---
description: "Full system design: architect produces spec, diagrams and coder briefs; coders build in parallel; integrator merges; reviewers verify"
---

Design and implement: $ARGUMENTS

1. Launch `architect` and `researcher` together (library/API research for risky modules). The architect uses the `srs-design` skill: spec, Mermaid architecture, modules with disjoint file ownership, interface contracts, a coder brief per module, and an interface table if electronics or 3D parts exist.
2. Show the user the module table in a few lines. Continue unless they objected or the plan changes scope or cost.
3. Create one worktree per module (`wt-new.sh`) and launch ALL coders (and `designer-3d` / `electronics` / `designer` parts) in one turn.
4. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN.
5. Launch the `integrator`; barrier. Then `reviewer` + `tester` (+ `security-tester` if relevant) in parallel on the integration branch; barrier. Fix blocking findings in a new wave, at most 2 rounds.
6. Report: what was built, branches, test results, reviewer verdict, what was not verified.
