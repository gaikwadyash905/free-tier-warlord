---
name: memory-management
description: "Use to persist, search, and prune durable cross-session facts, conventions, and gotchas using scripts/memory.py and CONTEXT.md."
---

# Memory Management (Hermes + Antigravity Pattern)

Keep session context lean while preserving hard-won knowledge across sessions.

## Two tiers of memory
1. **`CONTEXT.md`** (project-local, auto-loaded): architecture decisions, conventions, gotchas. Keep under ~60 lines.
2. **`~/.config/opencode/scripts/memory.py`** (local JSONL store in `.scratch/memory.jsonl` or `~/.local/share/opencode/memory.jsonl`): searchable durable facts across sessions without MCP overhead.

## Commands
```bash
python3 ~/.config/opencode/scripts/memory.py add "<fact>" --tag <tag> [--scope project|global]
python3 ~/.config/opencode/scripts/memory.py search "<query>" [--scope all|project|global]
python3 ~/.config/opencode/scripts/memory.py list [--scope all|project|global]
python3 ~/.config/opencode/scripts/memory.py prune --older-than 90d
```

## Rules
- Never store secrets, API keys, passwords, patient data, or personal PII.
- Store *why* a decision was made or *what* command/fix worked, not transient status.
- Prefer updating/merging existing entries over duplicating near-identical facts.
