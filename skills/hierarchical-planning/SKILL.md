---
name: hierarchical-planning
description: "Use to manage complex multi-step projects with the PLAN.md / CONTEXT.md system. Covers goal decomposition, milestone tracking, parallel agent assignment, and progress reporting."
---

## When to use
Any task that spans more than one session, involves multiple agents, or requires tracking milestones against a final goal.

## PLAN.md structure

```markdown
# Goal
One sentence: the final desired outcome and its success criterion.

# Milestones
- [ ] M1: <name> — <acceptance criterion>
- [ ] M2: <name> — <acceptance criterion>
- [x] M3: <name> — DONE <date>

# Tasks
## M1 — <name>
- [ ] T1.1 — <description> — owner: <agent> — branch: agent/<task> — status: pending
- [x] T1.2 — <description> — owner: <agent> — branch: agent/<task> — status: merged
- [ ] T1.3 — <description> — owner: <agent> — branch: — status: blocked (reason)

## M2 — <name>
- [ ] T2.1 — ...

# Who's working on what
| Agent | Branch | Owned files/paths | Status | Last commit |
|---|---|---|---|---|
| coder-a | agent/feature-x | src/parser.ts, src/parser.test.ts | running | abc1234 |
| architect | — | — | reported | — |

# Decisions
- <date>: chose X over Y because Z

# Next
<What the orchestrator does on the next turn, one sentence>
```

## CONTEXT.md structure

```markdown
# About
One paragraph: what this project is, its goals, its users.

# Decisions
- <date>: <decision> — <rationale>
- ...

# Conventions and gotchas
- <convention or trap, one line each>
```

## Orchestrator PLAN.md update protocol

| Event | Action |
|---|---|
| User gives new goal | Set `# Goal`, derive milestones, clear tasks table |
| User changes goal mid-flight | Update `# Goal`, update or add milestones, preserve completed tasks |
| Agent launching | Add row to "Who's working on what"; set task status = running |
| Agent reports | Update task status; update "Last commit"; note any blockers |
| Task merged | Mark task `[x]`; remove row from "Who's working on what" |
| Milestone done | Mark `[x]`; note date |
| Blocker found | Set status = blocked, add reason; update `# Next` |

## Decomposition rules

1. Break the goal into milestones (3–7 is healthy). Each milestone has a clear, testable end state.
2. Break each milestone into tasks. A task is small enough for one agent in one session.
3. Find tasks that share no files and no outputs → they can run in parallel.
4. Find tasks where task B needs task A's output → they must run sequentially.
5. Mark interface contracts: what does A produce that B consumes? Put this in the coder brief.

## Goal-change handling

If the user asks to change the goal or plan while agents are running:
1. Note all running agents and their branches.
2. Decide: will the change invalidate their work?
   - Yes: pause (do not re-launch), wait for their current commit, then redirect.
   - No: update PLAN.md and add the new requirement to future tasks only.
3. Never silently reuse a worktree for a different goal — create a fresh branch.

## Progress reporting

When asked for status, produce:
```
Goal: <one sentence>
Progress: M<n>/<total> milestones done, T<n>/<total> tasks done

Running:
- <agent> on branch agent/<task> (last commit: <sha> <message>)

Blocked:
- T<n>: <reason>

Next: <one sentence>
```
