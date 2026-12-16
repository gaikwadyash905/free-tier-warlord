# Checking this config

1. **Offline, 10 seconds** (no keys): `bash scripts/smoke.sh`. Runs the lint, guardrail rules, a worktree + ledger + barrier self-test in a throw-away repo, and the redaction test.
2. **Full schema validation** (what OpenCode itself will accept): `cd scripts/validate && npm install --ignore-scripts && node validate.mjs ..`. Decodes `opencode.jsonc`, every agent's and command's frontmatter against `@opencode/schema`, checks model ids, subagent targets, MCP prefixes, script references and about 600 permission-rule evaluations with OpenCode's own matcher (credentials stay denied for every agent).
3. **Your machine**:
   - `opencode agent list` shows 19 agents; `opencode mcp list` shows blender, kicad, context7, etc. (blender needs its add-on server started, kicad needs KiCad installed).
   - `bash scripts/models.sh check` makes one tool-call request per model (needs `NVIDIA_API_KEY`). Anything that is not PASS cannot drive an agent: swap it with `scripts/models.sh use`.
   - Barrier and plugin hooks log to `/tmp/opencode/barrier.log` and `/tmp/opencode/guardrails.log`. In a git repo, ask the orchestrator for a two-module task, watch `ledger.py status` (or `/status`), and confirm it waits until every agent reports before the integrator starts.
