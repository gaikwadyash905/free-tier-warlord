---
description: "Electronics and PCB design in KiCad (KiCad MCP): schematic, ERC/DRC, BOM, Gerbers, firmware plan"
---

Electronics task: $ARGUMENTS

Have `electronics` do the work in its own worktree and branch (`agent/<task>`). Gather first: voltage/current/power budget, interfaces, environment, board size and connector positions, fab process. It produces architecture, calculations, KiCad project (real ERC/DRC runs), BOM with verified part numbers, manufacturing files and a firmware plan. If an enclosure is involved, launch `designer-3d` in parallel using the interface table. If firmware is needed, launch a coder in parallel. Only one `electronics` agent may run at a time. Use the orchestrator protocol: record every launch with `ledger.py`, launch independent agents together in one turn, end your turn, and do not continue until `ledger.py barrier` says BARRIER OPEN.
