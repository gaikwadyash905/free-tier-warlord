---
description: "Self-develop ~/.config/opencode: audit recent gaps/lessons, add or refine skills/commands/agents/scripts, and verify with smoke.sh."
---

Self-develop: $ARGUMENTS

Load the `self-develop` skill and inspect recent `CONTEXT.md`, `scripts/memory.py list`, and `~/.config/opencode` logs (`/tmp/opencode/*.log` if present).
1. Identify the highest-value capability gap, friction point, or repeated manual workflow.
2. Implement the minimal clean upgrade (skill, command, script, or `agent-spawn.py` role), keeping all `.md` prompts concise.
3. Run `bash ~/.config/opencode/scripts/smoke.sh` and report exact results.
