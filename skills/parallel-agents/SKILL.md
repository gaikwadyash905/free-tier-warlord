---
name: parallel-agents
description: "Use to run several agents at once safely: split work into independent modules, one git worktree and branch per writer, a ledger barrier so nothing proceeds until every agent is done, one integrator to merge, review panels and best-of-N races."
---

## When parallel pays off (the default)
Parallelise by default: independent modules with a clear interface, research sub-questions, multi-lens review (correctness / security / behaviour), best-of-2 on a hard problem, tests written while code is implemented, code + enclosure + PCB for a hardware product.
Stay sequential only when step 2 needs step 1's output, or two tasks must edit the same files (give those to ONE agent).
Limits: at most 6 agents running at once (one shared 40 requests/minute provider limit), at most 4 coders, ONE `designer-3d` and ONE `electronics` at a time (one Blender, one KiCad server). Back off on HTTP 429.

## How OpenCode agents really behave (why the barrier exists)
- Subagents always run in the background. The launch returns a session id immediately.
- When a subagent goes idle, a `<background-result ... sessionID=... state=...>` message wakes the parent.
- There is no wait command. Never sleep or poll. The parent ends its turn and is woken per agent.
- "Background work still running" in a result only lists that agent's own children, not its siblings.
- `subagent_depth` is 1: only the orchestrator launches agents; specialists cannot.
So the orchestrator keeps its own ledger and may proceed ONLY when the ledger says every launched agent has reported.

## The barrier protocol
```bash
L=~/.config/opencode/scripts/ledger.py
python3 $L launch T1-auth coder-a --branch agent/auth --phase 2 --desc "auth module"
# ... launch calls for every agent of the wave, all in the same turn ...
# end the turn. On every <background-result>:
python3 $L done T1-auth --state done --note "12/12 tests"   # failed | blocked when appropriate
python3 $L barrier        # exit 0 BARRIER OPEN | exit 3 BARRIER CLOSED (lists who is still running)
python3 $L status         # table
```
- Set the subagent call's `description` to exactly the ledger id so a result maps to its entry.
- Each agent ends with `STATUS: DONE|BLOCKED|FAILED - <branch> - <summary>`. No STATUS line, an error or an empty result counts as failed.
- BARRIER CLOSED: write one line and end the turn. One agent finishing is never permission to continue.
- BARRIER OPEN: read all results, handle every failed/blocked entry, then start the next phase.
- `plugins/barrier.ts` backs this up: while the ledger shows running agents it refuses `integrator` launches and merge/rebase/checkout/branch-delete commands by the orchestrator. Entries older than 6 hours are ignored so a crashed agent cannot deadlock the run.

## Preconditions
1. `git status --short`: worktrees start from the last COMMIT, so uncommitted changes are invisible to them. If the task depends on them, ask the user to commit or stash first.
2. `wt-new.sh` adds `.scratch/` to `.git/info/exclude` automatically.
3. Split by file ownership: each writer owns a disjoint set of paths. Shared files (lockfiles, manifests, route tables, `__init__`/index exports, CI config) belong to the integrator and change after merging.

## Worktrees
```bash
bash ~/.config/opencode/scripts/wt-new.sh <task>                 # .scratch/wt/<task>, branch agent/<task>
bash ~/.config/opencode/scripts/wt-new.sh --integration <goal>   # .scratch/wt/integration-<goal>, agent/integration-<goal>
```
It prints the absolute path, is safe to re-run, never pushes. Dependencies are per worktree (`npm ci`, `python3 -m venv .venv && .venv/bin/pip install -r ...`).

## Coder brief (saved to `.scratch/briefs/<id>.md`)
```
Goal: <one sentence>
Worktree: <absolute path>
Branch: agent/<task>
Owned paths: <exact list>
Forbidden: everything else, incl. lockfiles, manifests, CI config, index re-exports
Interface: <signatures/contracts from the architect>
Acceptance: <exact commands that must pass>
Finish with a last line: STATUS: DONE|BLOCKED|FAILED - <branch> - <one line>
```

## Phases
1. Design: `architect` + `researcher` (+ domain agents) in parallel. Barrier.
2. Build: all coders / `designer-3d` / `electronics` / `designer` in parallel, one worktree each. Barrier.
3. Integrate: exactly one `integrator` merges every branch into `agent/integration-<goal>` and runs the full tests. Barrier.
4. Verify: `reviewer` + `tester` + `security-tester` (if relevant) in parallel on the integration branch. Barrier. Blocking findings go back to coders as a new wave; at most 2 fix rounds.
5. Report. The user's branch changes only after approval, and only as a fast-forward: `git merge --ff-only agent/integration-<goal>` from a clean main checkout. Never push.

## Review panel (parallel, read-only)
`reviewer` (correctness, maintainability), `security-tester` (authorized scope only), `tester` (run the tests, probe edge cases) on the same diff in one turn. Deduplicate and rank by severity.

## Race (best-of-2)
Two coders from different model families (e.g. `coder-a`, `coder-d`) implement the same spec in `agent/<task>-a` / `-b` with the same acceptance tests. Compare tests passing, diff size, complexity, reviewer opinion. Keep one, or let the integrator cherry-pick.

## Failure handling
- Slow is not failed. Never relaunch a running agent (the ledger refuses a duplicate id).
- Failed/blocked: inspect `git -C <wt> log --oneline` and `diff --stat` to see what survived. Send ONE specific follow-up to the same session, or launch a replacement under a new id on a different coder slot.
- A 404/401 model error: do not retry that slot; use another.

## Cleanup (only after the user accepts or rejects the result)
```bash
git worktree remove .scratch/wt/<task>    # never --force without approval
git branch -d agent/<task>                # merged branches only
```
`git worktree list` and `git branch --list 'agent/*' -vv` show what is left.
