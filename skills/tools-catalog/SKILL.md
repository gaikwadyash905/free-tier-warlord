---
name: tools-catalog
description: "Use when picking a tool: the connected MCP servers, what each is for, who may use it, privacy limits, plus the local security/reverse-engineering CLIs and Python venvs."
---

Use a connected MCP tool before writing a shell workaround. If a needed capability isn't here, tell the person what's missing; don't edit the config yourself.

## MCP servers
- `context7`: current library and framework docs. Use before writing code against an unfamiliar API.
- `deepwiki`: questions about PUBLIC GitHub repos. The question leaves the machine, so never use it for private code.
- `thinking`: structured step-by-step reasoning for hard planning or debugging.
- `memory`: durable, non-sensitive project facts and preferences only. Never medical, financial or personal data. Orchestrator only.
- `playwright`: isolated browser flows for tester, designer and security-tester.
- `mermaid`: diagrams rendered fully locally.
- `excalidraw`: local `.excalidraw` files with SVG/PNG export, fully local.
- `generate_image`: available only when a connected provider exposes a compatible image-generation model. No provider/model is hard-coded in this config. Step 5 Preview is vision-input/text-output, not an image generator. Public prompts only unless the provider's privacy terms have been reviewed.
- `canva`: DISABLED by default. To use it set `disabled: false` in opencode.jsonc and run `opencode mcp auth canva`. It can change real designs. Designer only.
- `blender`: live Blender control (MCP for Blender add-on): scene info, viewport screenshots, run Python, asset search. `designer-3d` only. Needs Blender open with the add-on server started. It executes arbitrary Python inside Blender.
- `kicad`: KiCad MCP Pro: project, schematic, PCB, ERC/DRC, BOM, Gerber export. `electronics` only. Needs KiCad 9+ installed (`kicad-cli`) and `uv`. It holds one active project (`set_project`).
- `mitre`: MITRE ATT&CK lookup. security-tester only.

## Local helpers (security and reverse engineering)
- CVE and advisory lookup: `~/.local/bin/cve` (NVD) and `~/.local/bin/osvq` (OSV.dev).
- Scanners in `~/.local/bin`: nmap, nuclei, gitleaks, trufflehog, trivy, gobuster, feroxbuster, subfinder, httpx, naabu, amass, osv-scanner. Authorised targets only.
- Python venv `~/.config/opencode/tools/venv`: capstone, pyelftools, lief, androguard, pwntools, yara-python, binwalk3, scapy, semgrep, bandit, pip-audit, python-pptx.
- CyberChef as a Node library: `NODE_PATH=~/.config/opencode/tools/node/node_modules node -e "(async()=>{const c=await require('cyberchef');console.log((await c.bake('48656c6c6f',c.fromHex)).toString())})()"` (the require returns a Promise, so await it).

## Privacy boundary
All model inference is hosted. There is no local/private LLM mode in this configuration. Do not send passwords, API keys, identifiable health records, confidential client data or unreleased IP to hosted models without explicit provider-policy review and user approval. The medical agent is for public literature and already-de-identified content only. The redactor is best-effort, not a guarantee. Remote MCPs, web search and hosted models may send prompts or excerpts outside the machine.

## Scripts in the config folder (`~/.config/opencode/scripts/`)
- `ledger.py launch|done|status|barrier|reset`: the orchestrator's agent ledger / barrier
- `wt-new.sh <task>` / `--integration <goal>`: create an agent worktree and branch
- `models.sh check|list`: test every model with a real tool call (needs NVIDIA_API_KEY)
- `validate/validate.mjs`: validate this whole config against the real schema
- `redact.py FILE`: remove personal identifiers locally before a model sees a document
- `smoke.sh [--live]`: offline checks of the config; `--live` also probes the models
