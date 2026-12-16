---
name: blender-workflow
description: "Use when modelling, texturing, lighting or rendering in Blender through the Blender MCP: setup check, safe scene handling, build-look-fix loop, scene units, export, DFM review."
---

## Prerequisites (tell the user if missing)
- Blender 3.0+ with the add-on installed once: `uvx mcp-for-blender install-addon`, then enable "Interface: MCP for Blender" in Preferences > Add-ons. Before each session: 3D viewport > N panel > "MCP for Blender" > "Start MCP Server" (host localhost, port 9876; override with BLENDER_HOST / BLENDER_PORT in opencode.jsonc).
- `uv` installed (the MCP server starts with `uvx mcp-for-blender`).
- If the server is unreachable, work code-only (CadQuery/OpenSCAD, or `blender --background --python script.py` when Blender is installed) and say plainly that no live scene was used.

## Loop: build, look, fix
1. `get_scene_info` first. A non-default scene that is not yours is the user's work: do not clear or overwrite it, report BLOCKED.
2. Set units: millimetres for printable parts (`scene.unit_settings.system = 'METRIC'`, `scale_length = 0.001`) and name every object and collection.
3. Build one part per `execute_blender_code` call; prefer modifiers (bevel, boolean, array, mirror) so the model stays editable. Keep scripts in `models/src/` so they regenerate the model.
4. After each major step, `look` from at least two angles; check dimensions numerically (`obj.dimensions`) rather than by eye. Fix floating parts, flipped normals, non-manifold edges (Mesh > Clean Up) and intersections.
5. Visuals only when asked: PBR materials, three-point or HDRI light, a named camera, Cycles or EEVEE render to `models/out/render_*.png`, then view the image.
6. Export: `.blend`, STL (apply modifiers, check non-manifold, scale 1.0 = mm), STEP only from CadQuery. List the file paths and sizes.

## DFM checklist
Overhangs above 45 degrees need supports or a redesign; minimum wall per process (FDM about 1.2 mm, SLA about 0.8 mm); hole tolerance +0.2 mm for FDM; fillet inside corners; no unsupported spans over about 10 mm; draft 1 to 3 degrees for moulding; keep tolerance stack-up in a table.

## Safety
`execute_blender_code` runs arbitrary Python with the user's file access. Write only under the worktree, no network, no reading credentials, nothing unrelated to the task. Only one `designer-3d` agent uses the shared Blender at a time.
