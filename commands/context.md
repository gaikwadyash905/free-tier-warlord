---
description: "Show or update CONTEXT.md. Use to record a decision, convention, or gotcha for future sessions."
---

Context: $ARGUMENTS

Current CONTEXT.md:
!`cat CONTEXT.md 2>/dev/null || echo "(no CONTEXT.md yet — run /start first)"`

If $ARGUMENTS is empty, just display the above.

If $ARGUMENTS contains a new decision, convention, or gotcha to record:
1. Read CONTEXT.md.
2. Add a concise entry under the matching section (Decisions / Conventions and gotchas / About).
3. Keep each entry to 1–2 lines. No secrets or personal data.
4. Confirm: "Added to CONTEXT.md: <entry summary>"
