#!/usr/bin/env python3
"""Offline unit tests for scripts/nim-proxy.py, scripts/memory.py, and scripts/scheduler.py."""
from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
import tempfile

SCRIPTS = pathlib.Path(__file__).resolve().parent


def load_mod(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_key_pool() -> None:
    proxy = load_mod("nim_proxy", "nim-proxy.py")
    pool = proxy.KeyPool(["k1", "k2"], rpm_limit=2)
    idx1, k1, w1 = pool.acquire()
    assert (idx1, k1, w1) == (0, "k1", 0.0)
    pool.mark_rate_limited(0, 10.0)
    idx2, k2, w2 = pool.acquire()
    assert (idx2, k2, w2) == (1, "k2", 0.0), f"expected rotation to k2, got {(idx2, k2, w2)}"
    pool.mark_disabled(1)
    idx3, k3, w3 = pool.acquire()
    assert idx3 == 0 and w3 > 0.0, "only k1 left and it is on cooldown"


def test_memory_and_scheduler() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        # Test memory.py secret guard and add/search
        r_sec = subprocess.run(
            [sys.executable, str(SCRIPTS / "memory.py"), "add", "nvapi-1234567890abcdef1234567890"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_sec.returncode == 1, "secret should be rejected"

        r_add = subprocess.run(
            [sys.executable, str(SCRIPTS / "memory.py"), "add", "use nim-proxy on port 11435", "--tag", "nim"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_add.returncode == 0, r_add.stderr

        r_srch = subprocess.run(
            [sys.executable, str(SCRIPTS / "memory.py"), "search", "11435", "--scope", "project"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_srch.returncode == 0 and "nim-proxy" in r_srch.stdout

        # Test scheduler.py add/list/run/remove
        r_sadd = subprocess.run(
            [sys.executable, str(SCRIPTS / "scheduler.py"), "--local", "add", "ping", "--in", "5m", "--cmd", "echo ok"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_sadd.returncode == 0, r_sadd.stderr

        r_srun = subprocess.run(
            [sys.executable, str(SCRIPTS / "scheduler.py"), "--local", "run", "ping"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_srun.returncode == 0 and "rc=0" in r_srun.stdout

        r_srm = subprocess.run(
            [sys.executable, str(SCRIPTS / "scheduler.py"), "--local", "remove", "ping"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert r_srm.returncode == 0


if __name__ == "__main__":
    test_key_pool()
    test_memory_and_scheduler()
    print("ok: nim-proxy key pool, memory secret-guard/search, and scheduler verified")
