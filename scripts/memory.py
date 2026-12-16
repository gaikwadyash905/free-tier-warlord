#!/usr/bin/env python3
"""Local durable cross-session memory store (Hermes-style, stdlib only).

Stores project-scoped facts in <project>/.scratch/memory.jsonl and global facts in
~/.local/share/opencode/memory.jsonl. Refuses obvious secrets before writing.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time
import uuid

SECRET_PATTERNS = [
    re.compile(r"nvapi-[A-Za-z0-9_-]{16,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def project_root(cwd: pathlib.Path | None = None) -> pathlib.Path:
    p = (cwd or pathlib.Path.cwd()).resolve()
    s = str(p)
    if "/.scratch/wt/" in s:
        return pathlib.Path(s.split("/.scratch/wt/", 1)[0])
    for parent in (p, *p.parents):
        if (parent / ".git").exists():
            return parent
    return p


def store_path(scope: str) -> pathlib.Path:
    if scope == "global":
        return pathlib.Path.home() / ".local" / "share" / "opencode" / "memory.jsonl"
    return project_root() / ".scratch" / "memory.jsonl"


def read_entries(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def write_entries(path: pathlib.Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries),
        encoding="utf-8",
    )
    tmp.replace(path)


def contains_secret(text: str) -> bool:
    return any(p.search(text) for p in SECRET_PATTERNS)


def parse_age_seconds(spec: str) -> float:
    m = re.fullmatch(r"(\d+)([smhd])", spec.strip().lower())
    if not m:
        raise ValueError(f"invalid duration '{spec}' (use e.g. 30d, 12h)")
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]
    return int(m.group(1)) * mult


def cmd_add(args: argparse.Namespace) -> int:
    fact = " ".join(args.fact).strip()
    if not fact:
        print("error: empty fact", file=sys.stderr)
        return 2
    if contains_secret(fact):
        print("error: refused to store potential secret/credential", file=sys.stderr)
        return 1
    path = store_path(args.scope)
    entries = read_entries(path)
    norm = fact.lower()
    for e in entries:
        if e.get("fact", "").strip().lower() == norm:
            e["updated_at"] = int(time.time())
            if args.tag and args.tag not in e.get("tags", []):
                e.setdefault("tags", []).append(args.tag)
            write_entries(path, entries)
            print(f"updated existing memory [{e['id']}] in {path}")
            return 0
    entry = {
        "id": uuid.uuid4().hex[:8],
        "fact": fact,
        "tags": [args.tag] if args.tag else [],
        "scope": args.scope,
        "created_at": int(time.time()),
    }
    entries.append(entry)
    write_entries(path, entries)
    print(f"saved [{entry['id']}] to {path}")
    return 0


def target_paths(scope: str) -> list[tuple[str, pathlib.Path]]:
    if scope == "all":
        return [("project", store_path("project")), ("global", store_path("global"))]
    return [(scope, store_path(scope))]


def cmd_list(args: argparse.Namespace) -> int:
    rows: list[dict] = []
    for sc, p in target_paths(args.scope):
        for e in read_entries(p):
            e.setdefault("scope", sc)
            rows.append(e)
    rows.sort(key=lambda x: x.get("updated_at", x.get("created_at", 0)), reverse=True)
    for e in rows[: args.limit]:
        tags = ",".join(e.get("tags", []))
        tag_str = f" [{tags}]" if tags else ""
        print(f"{e.get('id', '?')} ({e.get('scope')}){tag_str}: {e.get('fact')}")
    if not rows:
        print("(no memories)")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    terms = [t.lower() for t in " ".join(args.query).split() if t.strip()]
    if not terms:
        return cmd_list(args)
    matches: list[tuple[int, dict]] = []
    for sc, p in target_paths(args.scope):
        for e in read_entries(p):
            hay = (e.get("fact", "") + " " + " ".join(e.get("tags", []))).lower()
            score = sum(1 for t in terms if t in hay)
            if score > 0:
                e.setdefault("scope", sc)
                matches.append((score, e))
    matches.sort(key=lambda x: (x[0], x[1].get("created_at", 0)), reverse=True)
    for _, e in matches[: args.limit]:
        tags = ",".join(e.get("tags", []))
        tag_str = f" [{tags}]" if tags else ""
        print(f"{e.get('id', '?')} ({e.get('scope')}){tag_str}: {e.get('fact')}")
    if not matches:
        print("(no matches)")
    return 0


def cmd_prune(args: argparse.Namespace) -> int:
    cutoff = time.time() - parse_age_seconds(args.older_than)
    removed = 0
    for _, p in target_paths(args.scope):
        entries = read_entries(p)
        kept = [e for e in entries if e.get("updated_at", e.get("created_at", 0)) >= cutoff]
        if len(kept) != len(entries):
            removed += len(entries) - len(kept)
            write_entries(p, kept)
    print(f"pruned {removed} entries")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Local durable memory store")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add")
    p_add.add_argument("fact", nargs="+")
    p_add.add_argument("--tag", default="")
    p_add.add_argument("--scope", choices=("project", "global"), default="project")

    p_list = sub.add_parser("list")
    p_list.add_argument("--scope", choices=("all", "project", "global"), default="all")
    p_list.add_argument("--limit", type=int, default=20)

    p_search = sub.add_parser("search")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("--scope", choices=("all", "project", "global"), default="all")
    p_search.add_argument("--limit", type=int, default=20)

    p_prune = sub.add_parser("prune")
    p_prune.add_argument("--older-than", default="90d")
    p_prune.add_argument("--scope", choices=("all", "project", "global"), default="project")

    args = ap.parse_args()
    return {"add": cmd_add, "list": cmd_list, "search": cmd_search, "prune": cmd_prune}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
