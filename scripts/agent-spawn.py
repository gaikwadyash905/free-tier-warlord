#!/usr/bin/env python3
"""Dynamically create, list, or remove custom subagents (Antigravity-style).

Allows the orchestrator to define new specialist subagents with custom models
and permissions under agents/custom-<slug>.md, wire them into orchestrator.md,
and validate with lint-config.py.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "agents"
ORCH_FILE = AGENTS_DIR / "orchestrator.md"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,30}$")


def norm_name(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw.lower()).strip("-")
    if not slug.startswith("custom-"):
        slug = f"custom-{slug}"
    if not SLUG_RE.match(slug):
        raise ValueError(f"invalid agent slug: {slug}")
    return slug


def ensure_orch_perm(name: str, add: bool) -> None:
    text = ORCH_FILE.read_text(encoding="utf-8")
    rule = f"  - {{ action: subagent, resource: {name}, effect: allow }}"
    lines = text.splitlines()
    if add:
        if any(f"resource: {name}," in ln for ln in lines):
            return
        idx = next((i for i, ln in enumerate(lines) if "action: subagent," in ln), -1)
        if idx < 0:
            raise RuntimeError("could not find subagent permissions block in orchestrator.md")
        lines.insert(idx + 1, rule)
    else:
        lines = [ln for ln in lines if f"resource: {name}," not in ln]
    ORCH_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_create(args: argparse.Namespace) -> int:
    name = norm_name(args.name)
    perms: list[str] = []
    for mcp in args.allow_mcp:
        perms.append(f'  - {{ action: {mcp}_*, resource: "*", effect: allow }}')
    if args.read_only:
        perms.append('  - { action: edit, resource: "*", effect: deny }')
    if args.deny_shell:
        perms.append('  - { action: shell, resource: "*", effect: deny }')
    else:
        for pat in ("git push*", "git merge*", "git rebase*", "git reset --hard*"):
            perms.append(f'  - {{ action: shell, resource: "{pat}", effect: deny }}')
    perm_block = "permissions:\n" + "\n".join(perms) if perms else "permissions: []"
    content = (
        f"---\n"
        f'description: "{args.description.replace(chr(34), chr(39))}"\n'
        f"mode: subagent\n"
        f"hidden: true\n"
        f"model: {args.model}\n"
        f"{perm_block}\n"
        f"---\n"
        f"# {name}\n\n"
        f"{args.instructions.strip()}\n\n"
        f"- Locate before reading (<150 lines per read). Cite only observed files, symbols, and outputs.\n"
        f"- End your final message with: `STATUS: DONE|BLOCKED|FAILED - <branch or topic> - <one line>`\n"
    )
    target = AGENTS_DIR / f"{name}.md"
    target.write_text(content, encoding="utf-8")
    ensure_orch_perm(name, add=True)
    rc = subprocess.run([sys.executable, str(ROOT / "scripts" / "lint-config.py")], check=False).returncode
    if rc != 0:
        target.unlink(missing_ok=True)
        ensure_orch_perm(name, add=False)
        return rc
    print(f"created {name} -> {target}")
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    name = norm_name(args.name)
    target = AGENTS_DIR / f"{name}.md"
    if target.exists():
        target.unlink()
    ensure_orch_perm(name, add=False)
    print(f"removed {name}")
    return 0


def cmd_list(_args: argparse.Namespace) -> int:
    customs = sorted(AGENTS_DIR.glob("custom-*.md"))
    if not customs:
        print("(no custom agents)")
        return 0
    for p in customs:
        print(p.stem)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage dynamic custom subagents")
    sub = ap.add_subparsers(dest="subcommand", required=True)

    p_c = sub.add_parser("create")
    p_c.add_argument("name")
    p_c.add_argument("--model", default="nvidia/nemotron-ultra")
    p_c.add_argument("--description", required=True)
    p_c.add_argument("--instructions", required=True)
    p_c.add_argument("--allow-mcp", action="append", default=[])
    p_c.add_argument("--read-only", action="store_true")
    p_c.add_argument("--deny-shell", action="store_true")

    p_r = sub.add_parser("remove")
    p_r.add_argument("name")

    sub.add_parser("list")

    args = ap.parse_args()
    return {"create": cmd_create, "remove": cmd_remove, "list": cmd_list}[args.subcommand](args)


if __name__ == "__main__":
    raise SystemExit(main())
