# OpenCode multi-agent config

One orchestrator that runs a team of agents in parallel, free to run on NVIDIA NIM's trial tier. You talk only to the orchestrator.

## How it works

1. You describe a goal. The orchestrator splits it into independent pieces **and launches all of them at once, without being asked** (coders, 3D, PCB, research, ...).
2. Every coder works in its **own git worktree on its own branch** (`agent/<task>`, under `.scratch/wt/`), only on files it owns.
3. A ledger (`scripts/ledger.py`) records every launched agent. The orchestrator **does not proceed until every agent has reported**: it ends its turn after launching, and each agent's result wakes it; it checks the ledger and goes back to waiting until the barrier is open. `plugins/barrier.ts` backs this up by refusing `integrator` launches and merge commands while agents are still running.
4. When all coders are done, **one `integrator` agent** verifies each branch stayed in its files, merges them all into `agent/integration-<goal>`, wires shared files, and runs the full tests.
5. `reviewer` + `tester` (+ `security-tester`) check the integration branch in parallel. You get a report and one fast-forward command. Nothing is ever pushed, and your branch only moves when you approve.

## Agents (22)

| Agent | Role | Model |
|---|---|---|
| `orchestrator` | plans, fans out, waits, reports. Never edits code | Kimi K3.1 Pro |
| `coder-a..d` | implement in their own worktree | Laguna XS 2.1, MiniMax M3.1 Flash, GLM 5.3 Flash, Qwen 4 35B |
| `integrator` | the single merge + verify agent | Nemotron 3 Ultra |
| `designer-3d` | **Blender** via the Blender MCP; looks at its own viewport; CAD, STL/STEP, DFM | Kimi K3.1 Pro (vision) |
| `electronics` | **KiCad** via the KiCad MCP: schematic, PCB, ERC/DRC, BOM, Gerbers, firmware plan | Nemotron 3 Ultra |
| `reviewer`, `tester`, `security-tester`, `architect` | verification and design | Kimi, GLM Flash, Nemotron Ultra |
| `researcher`, `scientist`, `ai-systems`, `designer`, `medical`, `music`, `daily` | specialists | see `MODEL-ROUTING.md` |
| `worker`, `worker-fast`, `worker-vision` | dynamic Antigravity-style roles | Nemotron 3 Ultra, GLM 5.3 Flash, Kimi K3.1 Pro |

Slash commands: `/design`, `/parallel`, `/feature`, `/teamwork`, `/grill-me`, `/boost`, `/compact`, `/schedule`, `/proxy`, `/3d`, `/electronics`, `/status`, `/merge`, `/panel`, `/race`, `/test`, `/review`, and more (`commands/`).

## NIM Resilience Proxy (optional, recommended)
To handle NVIDIA NIM's ~40 requests/minute shared limit, rotate multiple keys (`NVIDIA_API_KEYS=k1,k2` or `~/.config/opencode/keys.json`), and fall back to OpenRouter `:free` or local Ollama on exhaustion:
```bash
bash ~/.config/opencode/scripts/models.sh proxy on      # starts scripts/nim-proxy.py & routes NIM through 127.0.0.1:11435
bash ~/.config/opencode/scripts/models.sh proxy status  # live RPM, retries, key rotations, fallbacks
bash ~/.config/opencode/scripts/models.sh proxy off     # restore direct NIM URL and stop proxy
```

## Setup

**1. Install** (back up any existing config first):
```bash
cp -r ~/.config/opencode ~/.config/opencode.bak 2>/dev/null
mkdir -p ~/.config/opencode && cp -r ./. ~/.config/opencode/
```
**2. Key:** create a free NVIDIA NIM key at <https://build.nvidia.com/> and `export NVIDIA_API_KEY=...` (shell profile). Optional: `OPENROUTER_API_KEY` for a manual fallback.

**3. Blender (3D agent)**: install Blender 3.0+ and `uv`, then once: `uvx mcp-for-blender install-addon` and enable *Interface: MCP for Blender* in Preferences > Add-ons. Each session: 3D viewport > `N` > *MCP for Blender* > **Start MCP Server**.

**4. KiCad (PCB agent)**: install KiCad 9+ (`kicad-cli` must be on PATH) and `uv`. The server (`kicad-mcp-pro`) starts on demand and needs Python 3.13, which `uvx` downloads on first run (the first start is slow; the timeout is 5 minutes).

**5. Check:**
```bash
bash ~/.config/opencode/scripts/smoke.sh            # offline checks
opencode agent list && opencode mcp list             # what OpenCode itself loaded
bash ~/.config/opencode/scripts/models.sh check      # real tool-call probe of each model
```
Optional full schema validation: `cd ~/.config/opencode/scripts/validate && npm install --ignore-scripts && node validate.mjs ..`

Use it in a git repository with at least one commit (worktrees start from the last commit).

## Limits you should know

- **One shared rate limit.** NIM's trial is about 40 requests/minute for the whole account and every agent shares it. The orchestrator caps itself at 6 running agents (4 coders). Heavy parallel runs will slow down; that is the price of free.
- **NIM is a credit-based trial** for development use, with phone verification. Free quotas and terms change; check yours.
- **Everything is hosted.** Prompts, code, images and tool output go to NVIDIA. There is no private mode. Do not send credentials, patient data, client-confidential material or unreleased IP without reading the terms; the orchestrator asks first.
- **One Blender and one KiCad server**, so only one `designer-3d` and one `electronics` agent run at a time. They run in parallel with everyone else. Blender's `execute_blender_code` runs arbitrary Python inside Blender; the agent is confined by prompt and permissions only.
- **The barrier is prompt + ledger + a fail-open plugin.** It cannot physically stop a model from ignoring its instructions. The plugin is verified against the real plugin types and a mock, not a live OpenCode: if a version of OpenCode changes the hook, the plugin logs it and the prompt rule still applies.
- AI output is not an engineering sign-off. DRC/ERC runs, tests and a human check of anything that gets manufactured or deployed are still needed.

## Safety defaults

Credentials (`.env`, `keys.json`, SSH/cloud keys, `auth.json`) are denied to every agent; force-push, pipe-to-shell/sudo, and recursive deletes of root/home are hard-denied by policy and by `plugins/guardrails.ts`; `sudo`, pushes, deploys, SSH and offensive scanners ask first. The orchestrator can edit `PLAN.md`, `CONTEXT.md`, `.scratch/briefs/`, and self-development skills/commands/custom-agents (core config edits ask).

## Layout
`opencode.jsonc` (providers, MCP, permissions) | `agents/` | `commands/` | `skills/` | `plugins/` (barrier, guardrails, loop-guard, local title) | `scripts/` (nim-proxy, memory, scheduler, ledger, wt-new, models, smoke, lint, validate, redact, android-test, screenshot) | `AGENTS.md` (rules for all agents) | `MODEL-ROUTING.md` | `TESTING.md`
