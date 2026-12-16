---
description: "Read-only implementation plan for a change. Explores code, produces goal / steps / risks / open questions. Does not edit files. Also updates PLAN.md if a final goal is stated."
---

Plan: $ARGUMENTS

Explore the codebase read-only (no edits). Then produce:
1. **Goal** — one sentence.
2. **Assumptions** — explicit.
3. **Files to change** — path, what changes, why.
4. **Ordered steps** — numbered, with estimated complexity.
5. **Agents needed** — which specialists and whether they can run in parallel.
6. **Tests to add** — what cases must pass.
7. **Risks and rollback** — what can go wrong; how to undo.
8. **Open questions** — anything ambiguous.

If $ARGUMENTS describes a final goal (not just a plan request), also update `PLAN.md`:
- Set the `# Goal` section to the stated goal.
- Add milestones derived from the steps.
- Leave `# Who's working on what` empty (orchestrator fills it when agents launch).
- Set `# Next` to the first action.

Do not edit any source files.
