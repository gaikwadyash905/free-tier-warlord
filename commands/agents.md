---
description: "List all agents, their models, and what they are for. Use to understand the team."
---

List the agent team for this project.

Print a table: Agent | Model | Use for | Key MCPs.

Then show:
!`ls ~/.config/opencode/agents/*.md 2>/dev/null | xargs -I{} basename {} .md | sort`

And summarise what is running right now (the ledger is the source of truth):
!`python3 ~/.config/opencode/scripts/ledger.py status 2>&1 | head -n 20`
!`git branch --list 'agent/*' 2>/dev/null | head -n 10`
!`git worktree list 2>/dev/null | head -n 10`
