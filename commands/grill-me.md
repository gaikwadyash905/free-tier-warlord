---
description: "Interactive design interview to resolve ambiguities, constraints, and architecture decisions before building."
---

Grill me on: $ARGUMENTS

Do NOT write code or launch coders yet. Conduct a focused, high-signal interview to surface hidden assumptions and design decisions:

1. Explore the current repo read-only (locate key files with `grep`/`glob` first) so you only ask questions the codebase doesn't already answer.
2. Ask 3–5 sharp questions at a time using `question` (or a numbered list if open-ended), covering:
   - **Scope & non-goals**: what is explicitly out of scope?
   - **Interfaces & data flow**: contracts, schemas, error handling, edge cases.
   - **Tradeoffs**: latency vs. accuracy, free-tier NIM budget vs. parallelism, simplicity vs. extensibility.
   - **Verification**: what exact test/command proves it works?
3. After the user answers, summarize the agreed design decisions, update `CONTEXT.md` (if durable) and `PLAN.md` (milestones + next step), and ask whether to proceed with `/teamwork` or `/build`.
