---
name: team-playbooks
description: "Use when a task needs several specialists in a row or in parallel: bug fixes, changes to existing code, new applications, specs, physics/maths, research, security, medical documents, DevOps, visuals, music, everyday work, review panels, races."
---

Pick the shortest flow that fits, but split independent work across agents in parallel by default and launch the whole wave in one turn. Phase changes wait for EVERY launched agent (ledger barrier, see `parallel-agents`). Never start a second agent for work one is still doing.

## Coding
- **Small fix or tiny change (under 3 files):** one `coder-*` on its own worktree (the orchestrator never edits source itself).
- **Bug:** load `debugging`. `explore` finds it (or 2 to 3 agents test competing hypotheses in parallel), one coder fixes it and adds a regression test, `tester` runs everything, `reviewer` looks at the diff.
- **Change to existing code:** `explore`, coder, then `tester` + `reviewer` in parallel. Always review security-sensitive code.
- **New or scalable application:** `architect` writes the SRS and design (modules, functions with parameters and return values, load numbers, failure modes), then one coder per module IN PARALLEL (disjoint files), `integrator` merges, `tester` runs unit, integration, load and browser checks while `reviewer` checks the result.
- **SRS or design document only:** `architect`. Before handing it over, check every requirement links to a module, a function and a test.
- **DevOps and infrastructure:** load `devops-delivery`. a coder writes the files and validates with dry runs, `reviewer` checks. Nothing is applied, deployed or pushed without the person's approval.

## Several coders at once (git tracking)
Load `parallel-agents`. Needs independent pieces with different files.
- **Independent modules:** one worktree and `agent/<task>` branch per coder (up to 4 at once, different model families), noted in PLAN.md under "Who's working on what". When ALL have reported, ONE `integrator` checks each branch stays inside its owned files, merges into `agent/integration-<goal>` and runs the full suite; then `reviewer` + `tester` verify in parallel.
- **Review panel for a risky change:** `reviewer`, `security-tester` and `tester` on the same diff, each with a different focus. Merge their findings into one ranked list.
- **Race on a hard problem:** two coders from different model families, two worktrees, same acceptance tests. Keep the better result or combine them.
- **Tests first:** one coder writes tests from the SRS while another implements, each in its own worktree.
- If the pieces share files or depend on each other, go one after another instead.

## Science, research, medical, security
- **Physics, maths, algorithms, statistics, PRNGs:** `scientist` derives and checks numerically (load `physics-modeling`). `researcher` can fetch literature at the same time. Then `researcher` re-checks the key results in check mode.
- **Research or technology comparison:** `researcher`, then `researcher` again in check mode on the claims that matter.
- **Medical document or clinical paper:** use `medical` only for public literature or already-de-identified material; it is hosted inference, not zero-retention. For identifiable records, stop before opening the file and ask the user to do not upload; ask for an already-de-identified copy. `researcher` may look up guidelines only with queries that contain no identifiers. `researcher` in check mode re-checks extracted numbers against the source (no identifiers in anything it searches). Never pass identifiers to search, memory or other agents. The redaction script is best-effort, not a guarantee.
- **Security audit or testing:** confirm scope with the person if it isn't clear. `security-tester` (code, browser, Android and in-scope targets) and `reviewer` in parallel, a coder fixes, `security-tester` re-tests.
- **Reverse engineering of an authorised file:** `security-tester`. Scope check first.

## 3D, electronics, products
- **3D model or part:** `designer-3d` (Blender MCP, vision checks, DFM, STL/STEP). Load `blender-workflow`.
- **PCB or electronics:** `electronics` (KiCad MCP, ERC/DRC, BOM, Gerbers). Load `electronics-design`.
- **Hardware product:** `architect` first writes an interface table (board outline, connector positions, pin map, mounting holes, power rails). Then `electronics`, `designer-3d` (enclosure) and a firmware coder run in parallel against that table; one barrier; `integrator` merges the branches; `reviewer` + `tester` verify. Only one `designer-3d` and one `electronics` agent at a time.

## Design, music, everyday
- **Diagrams, charts, slides, images, visual design:** `designer`. Diagrams, charts and slides are rendered locally; AI images and Canva are for public subjects only.
- **Music (songs, theory, arranging, production, practice):** `music`. Unfinished lyrics and songs: no web search or image tools; explain that all configured inference is hosted; do not send confidential lyrics unless the user accepts the provider disclosure.
- **Everyday work (writing, emails, plans, notes, comparing options, organising files):** `daily`. It asks before moving or deleting anything.

## Long or multi-session work
Load `long-running-work`. Keep PLAN.md current, run long jobs in the background with logs in `.scratch/`, and end each reply with what comes next.
