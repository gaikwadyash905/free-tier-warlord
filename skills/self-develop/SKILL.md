---
name: self-develop
description: "Proactively extend ~/.config/opencode (skills, commands, custom agents, scripts, memory) when gaps or repeatable workflows are discovered, and verify with smoke.sh."
---

# Self-Development Loop (Hermes Pattern)

Extend `~/.config/opencode` proactively—with or without being asked—whenever you hit a capability gap, solve a non-trivial setup, or see a repeated pattern:

1. **Choose the smallest surface** (Hermes footprint ladder):
   - Durable fact/gotcha -> `python3 ~/.config/opencode/scripts/memory.py add "<fact>" --tag <tag>`
   - Reusable workflow -> `~/.config/opencode/skills/<name>/SKILL.md` (<100 lines)
   - User shortcut -> `~/.config/opencode/commands/<name>.md`
   - Custom role/permissions -> `python3 ~/.config/opencode/scripts/agent-spawn.py create ...`
   - Automation/helper -> `~/.config/opencode/scripts/<name>.py` or `.sh`
2. **Keep prompts lean**: keep `AGENTS.md` <4 KB, `orchestrator.md` <7 KB, specialist agents <3.5 KB.
3. **Mandatory verification gate**: after ANY edit to `~/.config/opencode/`, run:
   ```bash
   bash ~/.config/opencode/scripts/smoke.sh
   ```
   Never leave `~/.config/opencode/` in a failing state. Never store secrets or `keys.json` in git-tracked files.
