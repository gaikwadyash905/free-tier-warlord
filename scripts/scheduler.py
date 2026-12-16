#!/usr/bin/env python3
"""Hermes-style local job & timer scheduler for OpenCode (stdlib only).

Manages recurring cron jobs and one-shot timers in ~/.local/share/opencode/cron/jobs.json
(or <project>/.scratch/cron/jobs.json with --local).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import time

CRON_RE = re.compile(r"^(\S+\s+){4}\S+$")


def base_dir(local: bool) -> pathlib.Path:
    if local:
        return pathlib.Path.cwd() / ".scratch" / "cron"
    return pathlib.Path.home() / ".local" / "share" / "opencode" / "cron"


def load_jobs(path: pathlib.Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_jobs(path: pathlib.Path, jobs: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(jobs, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def parse_delay(spec: str) -> int:
    m = re.fullmatch(r"(\d+)([smhd])", spec.strip().lower())
    if not m:
        raise ValueError(f"invalid delay '{spec}' (use e.g. 30s, 15m, 2h, 1d)")
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]
    return int(m.group(1)) * mult


def cmd_add(args: argparse.Namespace) -> int:
    bdir = base_dir(args.local)
    jpath = bdir / "jobs.json"
    jobs = load_jobs(jpath)
    if bool(args.cron) == bool(args.in_delay):
        print("error: specify exactly one of --cron or --in", file=sys.stderr)
        return 2
    if args.cron and not CRON_RE.match(args.cron.strip()):
        print("error: --cron must be a 5-field cron expression", file=sys.stderr)
        return 2
    job = {
        "name": args.name,
        "cmd": args.cmd,
        "cwd": str(pathlib.Path.cwd()),
        "cron": args.cron.strip() if args.cron else None,
        "run_at": int(time.time()) + parse_delay(args.in_delay) if args.in_delay else None,
        "created_at": int(time.time()),
        "last_run": None,
        "last_rc": None,
    }
    jobs[args.name] = job
    save_jobs(jpath, jobs)
    print(f"scheduled '{args.name}' ({'cron: ' + job['cron'] if job['cron'] else 'in ' + args.in_delay})")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    jobs = load_jobs(base_dir(args.local) / "jobs.json")
    if not jobs:
        print("(no scheduled jobs)")
        return 0
    for name, j in sorted(jobs.items()):
        when = f"cron={j['cron']}" if j.get("cron") else f"at={time.strftime('%Y-%m-%d %H:%M', time.localtime(j['run_at']))}"
        rc = j.get("last_rc")
        status = f"last_rc={rc}" if rc is not None else "never_run"
        print(f"{name:20s} {when:24s} {status:12s} {j['cmd']}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    bdir = base_dir(args.local)
    jpath = bdir / "jobs.json"
    jobs = load_jobs(jpath)
    if args.name not in jobs:
        print(f"error: unknown job '{args.name}'", file=sys.stderr)
        return 1
    j = jobs[args.name]
    log_dir = bdir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{args.name}.log"
    ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    proc = subprocess.run(j["cmd"], shell=True, cwd=j.get("cwd") or None, capture_output=True, text=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"=== {ts} rc={proc.returncode} ===\n{proc.stdout}{proc.stderr}\n")
    j["last_run"] = int(time.time())
    j["last_rc"] = proc.returncode
    save_jobs(jpath, jobs)
    print(f"ran '{args.name}' rc={proc.returncode} (log: {log_file})")
    return proc.returncode


def cmd_logs(args: argparse.Namespace) -> int:
    log_file = base_dir(args.local) / "logs" / f"{args.name}.log"
    if not log_file.exists():
        print("(no logs yet)")
        return 0
    lines = log_file.read_text(encoding="utf-8").splitlines()
    print("\n".join(lines[-args.tail :]))
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    jpath = base_dir(args.local) / "jobs.json"
    jobs = load_jobs(jpath)
    if args.name not in jobs:
        print(f"error: unknown job '{args.name}'", file=sys.stderr)
        return 1
    del jobs[args.name]
    save_jobs(jpath, jobs)
    print(f"removed '{args.name}'")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenCode local job & timer scheduler")
    ap.add_argument("--local", action="store_true", help="Store in .scratch/cron instead of ~/.local/share/opencode/cron")
    sub = ap.add_subparsers(dest="subcommand", required=True)

    p_add = sub.add_parser("add")
    p_add.add_argument("name")
    p_add.add_argument("--cron", default="")
    p_add.add_argument("--in", dest="in_delay", default="")
    p_add.add_argument("--cmd", required=True)

    sub.add_parser("list")

    p_run = sub.add_parser("run")
    p_run.add_argument("name")

    p_logs = sub.add_parser("logs")
    p_logs.add_argument("name")
    p_logs.add_argument("--tail", type=int, default=40)

    p_rm = sub.add_parser("remove")
    p_rm.add_argument("name")

    args = ap.parse_args()
    return {"add": cmd_add, "list": cmd_list, "run": cmd_run, "logs": cmd_logs, "remove": cmd_remove}[args.subcommand](args)


if __name__ == "__main__":
    raise SystemExit(main())
