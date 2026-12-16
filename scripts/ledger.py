#!/usr/bin/env python3
"""Agent ledger: the orchestrator's barrier.

The ledger is a small JSON file at <project>/.scratch/ledger.json that lists every agent the
orchestrator launched and whether it has reported. The orchestrator may only move to the next
phase when `barrier` exits 0 (nothing still running). plugins/barrier.ts reads the same file
and blocks premature merges / integrator launches.

Usage (stdlib only; run from anywhere inside the project, including a worktree):
  ledger.py launch <id> <agent> [--branch B] [--session SID] [--phase P] [--desc TEXT]
  ledger.py done   <id> [--state done|failed|blocked] [--note TEXT]
  ledger.py status                 table of all entries (exit 0)
  ledger.py barrier [--phase P]    exit 0 = BARRIER OPEN, exit 3 = still running (lists who)
  ledger.py reset                  archive the ledger and start a fresh one (new goal)

States: running -> done | failed | blocked.  `failed` and `blocked` also count as "finished"
for the barrier (the agent stopped), but the orchestrator must handle them before moving on.
"""
import argparse, datetime, fcntl, json, os, subprocess, sys

TERMINAL = {"done", "failed", "blocked"}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def project_root():
    try:
        common = subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            stderr=subprocess.DEVNULL, text=True).strip()
        return os.path.dirname(common)  # main checkout even when run inside a worktree
    except Exception:
        return os.getcwd()


ROOT = project_root()
DIR = os.path.join(ROOT, ".scratch")
PATH = os.path.join(DIR, "ledger.json")


class Locked:
    def __enter__(self):
        os.makedirs(DIR, exist_ok=True)
        self.fh = open(os.path.join(DIR, ".ledger.lock"), "w")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


def load():
    try:
        with open(PATH) as f:
            data = json.load(f)
        if not isinstance(data.get("tasks"), dict):
            raise ValueError("bad ledger")
        return data
    except FileNotFoundError:
        return {"version": 1, "tasks": {}}
    except (ValueError, json.JSONDecodeError):
        sys.exit(f"ledger: {PATH} is corrupt; run `ledger.py reset` (the old file is kept as .bad)")


def save(data):
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, PATH)


def running(data, phase=None):
    return {k: v for k, v in data["tasks"].items()
            if v.get("state") not in TERMINAL and (phase is None or v.get("phase") == phase)}


def cmd_launch(a):
    with Locked():
        d = load()
        cur = d["tasks"].get(a.id)
        if cur and cur.get("state") not in TERMINAL:
            sys.exit(f"ledger: '{a.id}' is already running; do not launch it twice "
                     f"(send a follow-up to its session instead)")
        d["tasks"][a.id] = {"agent": a.agent, "branch": a.branch or "", "session": a.session or "",
                            "phase": a.phase or "", "desc": a.desc or "", "state": "running",
                            "started": now(), "finished": "", "note": ""}
        save(d)
    print(f"launched {a.id} ({a.agent}); running now: {len(running(d))}")


def cmd_done(a):
    with Locked():
        d = load()
        t = d["tasks"].get(a.id)
        if not t:
            sys.exit(f"ledger: unknown id '{a.id}'. Known: {', '.join(d['tasks']) or '(none)'}")
        t.update(state=a.state, finished=now(), note=a.note or t.get("note", ""))
        save(d)
    left = running(d)
    print(f"{a.id} -> {a.state}; still running: {len(left)}" + (f" ({', '.join(left)})" if left else ""))


def cmd_status(a):
    d = load()
    if not d["tasks"]:
        print("(ledger empty)")
        return
    print(f"{'ID':<22}{'AGENT':<16}{'STATE':<9}{'PHASE':<8}{'BRANCH':<30}NOTE")
    for k, v in sorted(d["tasks"].items(), key=lambda kv: kv[1].get("started", "")):
        print(f"{k:<22}{v['agent']:<16}{v['state']:<9}{v.get('phase',''):<8}{v.get('branch',''):<30}{v.get('note','')[:60]}")
    bad = [k for k, v in d["tasks"].items() if v["state"] in ("failed", "blocked")]
    if bad:
        print(f"\nneeds handling: {', '.join(bad)}")


def cmd_barrier(a):
    d = load()
    left = running(d, a.phase)
    if not left:
        n = len([1 for v in d["tasks"].values() if not a.phase or v.get("phase") == a.phase])
        print(f"BARRIER OPEN: all {n} launched agents have reported.")
        bad = [k for k, v in d["tasks"].items() if v["state"] in ("failed", "blocked")
               and (not a.phase or v.get("phase") == a.phase)]
        if bad:
            print(f"WARNING: handle before moving on -> {', '.join(bad)}")
        return 0
    print("BARRIER CLOSED: still running -> " + ", ".join(f"{k} ({v['agent']})" for k, v in left.items()))
    print("Do nothing else: end your turn. Each agent wakes you when it finishes.")
    return 3


def cmd_reset(a):
    with Locked():
        if os.path.exists(PATH):
            os.replace(PATH, os.path.join(DIR, "ledger-" + now().replace(":", "") + ".json"))
        save({"version": 1, "tasks": {}})
    print("ledger reset (previous one archived in .scratch/)")


def main():
    p = argparse.ArgumentParser(prog="ledger.py")
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("launch"); s.add_argument("id"); s.add_argument("agent")
    s.add_argument("--branch"); s.add_argument("--session"); s.add_argument("--phase"); s.add_argument("--desc")
    s.set_defaults(fn=cmd_launch)
    s = sp.add_parser("done"); s.add_argument("id")
    s.add_argument("--state", choices=sorted(TERMINAL), default="done"); s.add_argument("--note")
    s.set_defaults(fn=cmd_done)
    sp.add_parser("status").set_defaults(fn=cmd_status)
    s = sp.add_parser("barrier"); s.add_argument("--phase"); s.set_defaults(fn=cmd_barrier)
    sp.add_parser("reset").set_defaults(fn=cmd_reset)
    a = p.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
