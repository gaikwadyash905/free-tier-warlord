---
description: "Set or change the project goal. Updates PLAN.md and resets milestones/tasks."
---

Set goal: $ARGUMENTS

1. Read the current PLAN.md.
2. Update (or create) PLAN.md with:
   - `# Goal`: $ARGUMENTS
   - `# Milestones`: derived from the goal (ask if unclear)
   - `# Tasks`: empty checklist per milestone
   - `# Who's working on what`: empty table
   - `# Next`: first action to take
3. Keep CONTEXT.md `# About` section consistent with the new goal.
4. Confirm: "Goal set. PLAN.md updated. Next: <first action>"

If $ARGUMENTS is empty, show the current goal from PLAN.md.
