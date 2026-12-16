#!/usr/bin/env python3
"""Local OpenAI-compatible resilience proxy for NVIDIA NIM free tier.

Inspired by Hermes Agent's rate-limit backoff, key rotation, and fallback ladder.
Sits between OpenCode and NVIDIA NIM (default: http://127.0.0.1:11435/v1) to provide:
  1. Multi-key pool & automatic rotation on 429 / 401 / 403
  2. Sliding-window RPM pacing (default 38 req/min under NIM's 40 req/min limit)
  3. Jittered exponential backoff honoring Retry-After headers
  4. Automatic fallback ladder: NIM -> secondary NIM model -> OpenRouter :free -> Ollama
  5. Full SSE streaming + tool-calling pass-through + /health & /stats endpoints

Usage:
  python3 scripts/nim-proxy.py serve [--port 11435] [--rpm 38]
  python3 scripts/nim-proxy.py start [--port 11435] [--rpm 38]
  python3 scripts/nim-proxy.py stop
  python3 scripts/nim-proxy.py status
"""
from __future__ import annotations

import argparse
import collections
import http.server
import json
import os
import pathlib
import random
import signal
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = int(os.environ.get("NIM_PROXY_PORT", "11435"))
DEFAULT_RPM = int(os.environ.get("NIM_PROXY_RPM", "38"))
NIM_BASE = os.environ.get("NIM_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
OLLAMA_BASE = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")

RUNTIME_DIR = pathlib.Path("/tmp/opencode")
PID_FILE = RUNTIME_DIR / "nim-proxy.pid"
LOG_FILE = RUNTIME_DIR / "nim-proxy.log"
KEYS_FILE = pathlib.Path.home() / ".config" / "opencode" / "keys.json"

NIM_FALLBACK_MODELS = [
    "z-ai/glm-5.3-flash",
    "minimaxai/minimax-m3.1-flash",
    "nvidia/nemotron-3-ultra-550b-a55b",
]
OPENROUTER_FALLBACK_MODEL = os.environ.get(
    "NIM_PROXY_OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free"
)
OLLAMA_FALLBACK_MODEL = os.environ.get("NIM_PROXY_OLLAMA_MODEL", "")


def load_nim_keys() -> list[str]:
    """Load NVIDIA NIM API keys from NVIDIA_API_KEYS, NVIDIA_API_KEY, and optional keys.json."""
    keys: list[str] = []
    for raw in (os.environ.get("NVIDIA_API_KEYS", ""), os.environ.get("NVIDIA_API_KEY", "")):
        for k in raw.split(","):
            k = k.strip()
            if k and k not in keys:
                keys.append(k)
    if KEYS_FILE.exists():
        try:
            data = json.loads(KEYS_FILE.read_text(encoding="utf-8"))
            for k in data.get("nvidia", []):
                k = str(k).strip()
                if k and k not in keys:
                    keys.append(k)
        except Exception:
            pass
    return keys


class KeyPool:
    """Thread-safe key pool with per-key sliding-window RPM pacing and cooldowns."""

    def __init__(self, keys: list[str], rpm_limit: int = DEFAULT_RPM) -> None:
        self._lock = threading.Lock()
        self.keys = list(keys)
        self.rpm_limit = max(1, rpm_limit)
        self.index = 0
        self.windows: dict[int, collections.deque[float]] = {
            i: collections.deque() for i in range(len(self.keys))
        }
        self.cooldown_until: dict[int, float] = {}
        self.disabled: set[int] = set()
        self.stats: dict[str, Any] = {
            "started_at": time.time(),
            "requests": 0,
            "retries": 0,
            "rate_limits": 0,
            "key_rotations": 0,
            "fallbacks_openrouter": 0,
            "fallbacks_ollama": 0,
            "errors": 0,
        }

    def record_stat(self, field: str, delta: int = 1) -> None:
        with self._lock:
            self.stats[field] = self.stats.get(field, 0) + delta

    def snapshot_stats(self) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            per_key = []
            for i in range(len(self.keys)):
                dq = self.windows[i]
                while dq and now - dq[0] > 60.0:
                    dq.popleft()
                per_key.append(
                    {
                        "index": i,
                        "rpm": len(dq),
                        "cooldown_remaining_s": max(0.0, round(self.cooldown_until.get(i, 0.0) - now, 2)),
                        "disabled": i in self.disabled,
                    }
                )
            return {
                **self.stats,
                "uptime_s": round(now - self.stats["started_at"], 1),
                "active_key_index": self.index,
                "key_count": len(self.keys),
                "rpm_limit_per_key": self.rpm_limit,
                "keys": per_key,
            }

    def acquire(self) -> tuple[int, str, float]:
        """Return (key_idx, api_key, wait_seconds) for the best available key."""
        with self._lock:
            if not self.keys:
                return -1, "", 0.0
            now = time.time()
            best_idx = -1
            best_wait = float("inf")
            for offset in range(len(self.keys)):
                idx = (self.index + offset) % len(self.keys)
                if idx in self.disabled:
                    continue
                dq = self.windows[idx]
                while dq and now - dq[0] > 60.0:
                    dq.popleft()
                cd_wait = max(0.0, self.cooldown_until.get(idx, 0.0) - now)
                rpm_wait = 0.0
                if len(dq) >= self.rpm_limit:
                    rpm_wait = max(0.0, 60.0 - (now - dq[0]) + 0.05)
                wait = max(cd_wait, rpm_wait)
                if wait == 0.0:
                    self.index = idx
                    dq.append(now)
                    return idx, self.keys[idx], 0.0
                if wait < best_wait:
                    best_wait = wait
                    best_idx = idx
            if best_idx < 0:
                return -1, "", 0.0
            self.index = best_idx
            self.windows[best_idx].append(now + best_wait)
            return best_idx, self.keys[best_idx], best_wait

    def mark_rate_limited(self, idx: int, cooldown_s: float) -> None:
        with self._lock:
            self.cooldown_until[idx] = max(self.cooldown_until.get(idx, 0.0), time.time() + cooldown_s)
            if len(self.keys) > 1:
                self.index = (idx + 1) % len(self.keys)
                self.stats["key_rotations"] += 1

    def mark_disabled(self, idx: int) -> None:
        with self._lock:
            self.disabled.add(idx)
            if len(self.keys) > 1:
                self.index = (idx + 1) % len(self.keys)
                self.stats["key_rotations"] += 1


def parse_retry_after(headers: Any) -> float | None:
    if not headers:
        return None
    val = headers.get("Retry-After") or headers.get("retry-after")
    if not val:
        return None
    try:
        secs = float(val)
        return secs if secs > 0 else None
    except ValueError:
        return None


def jittered_backoff(attempt: int, base: float = 1.0, cap: float = 8.0) -> float:
    delay = min(cap, base * (2 ** max(0, attempt - 1)))
    return delay * random.uniform(0.85, 1.25)


POOL = KeyPool(load_nim_keys(), DEFAULT_RPM)


class ProxyHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        try:
            RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
            with LOG_FILE.open("a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {self.address_string()} {fmt % args}\n")
        except Exception:
            pass

    def _send_json(self, code: int, payload: Any) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "keys": len(POOL.keys), "rpm_limit": POOL.rpm_limit})
            return
        if self.path == "/stats":
            self._send_json(200, POOL.snapshot_stats())
            return
        if self.path.startswith("/v1/models"):
            self._forward_simple("GET", b"")
            return
        self._send_json(404, {"error": {"message": f"Unknown path: {self.path}"}})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length) if length > 0 else b""
        self._forward_with_resilience(body)

    def _forward_simple(self, method: str, body: bytes) -> None:
        idx, key, wait = POOL.acquire()
        if wait > 0:
            time.sleep(min(wait, 5.0))
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        req = urllib.request.Request(NIM_BASE + self.path.removeprefix("/v1"), data=body or None, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
        except Exception as e:
            self._send_json(502, {"error": {"message": str(e)}})

    def _attempt_upstream(self, url: str, api_key: str, body: bytes, timeout: int = 300) -> tuple[int, dict[str, str], Any]:
        headers = {"Content-Type": "application/json", "Accept": self.headers.get("Accept", "*/*")}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        resp = urllib.request.urlopen(req, timeout=timeout)
        return resp.status, dict(resp.headers.items()), resp

    def _stream_or_send(self, status: int, resp_headers: dict[str, str], resp: Any) -> None:
        ctype = resp_headers.get("Content-Type", "application/json")
        is_sse = "text/event-stream" in ctype.lower()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        if is_sse:
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                resp.close()
        else:
            data = resp.read()
            resp.close()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def _forward_with_resilience(self, body: bytes) -> None:
        POOL.record_stat("requests")
        suffix = self.path.removeprefix("/v1")
        nim_url = NIM_BASE + suffix
        max_attempts = max(3, len(POOL.keys) * 2)
        last_err: tuple[int, bytes] = (502, b'{"error":{"message":"No NVIDIA_API_KEY configured"}}')

        for attempt in range(1, max_attempts + 1):
            idx, key, wait = POOL.acquire()
            if idx < 0:
                break
            if wait > 0:
                time.sleep(min(wait, 10.0))
            try:
                status, hdrs, resp = self._attempt_upstream(nim_url, key, body)
                self._stream_or_send(status, hdrs, resp)
                return
            except urllib.error.HTTPError as e:
                err_body = e.read()
                last_err = (e.code, err_body)
                if e.code == 429:
                    POOL.record_stat("rate_limits")
                    ra = parse_retry_after(e.headers)
                    cd = min(ra, 15.0) if ra else jittered_backoff(attempt)
                    POOL.mark_rate_limited(idx, cd)
                    if attempt < max_attempts:
                        POOL.record_stat("retries")
                        time.sleep(min(cd, 6.0))
                        continue
                elif e.code in (401, 403):
                    POOL.mark_disabled(idx)
                    if attempt < max_attempts:
                        POOL.record_stat("retries")
                        continue
                elif e.code in (500, 502, 503, 504) and attempt < max_attempts:
                    POOL.record_stat("retries")
                    time.sleep(jittered_backoff(attempt, base=0.8, cap=4.0))
                    continue
                else:
                    POOL.record_stat("errors")
                    self.send_response(e.code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(err_body)))
                    self.end_headers()
                    self.wfile.write(err_body)
                    return
            except Exception as e:
                last_err = (502, json.dumps({"error": {"message": str(e)}}).encode("utf-8"))
                if attempt < max_attempts:
                    POOL.record_stat("retries")
                    time.sleep(jittered_backoff(attempt, base=0.8, cap=4.0))
                    continue

        # Fallback 1: OpenRouter :free
        or_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if or_key and suffix == "/chat/completions":
            try:
                payload = json.loads(body.decode("utf-8"))
                payload["model"] = OPENROUTER_FALLBACK_MODEL
                fb_body = json.dumps(payload).encode("utf-8")
                status, hdrs, resp = self._attempt_upstream(OPENROUTER_BASE + suffix, or_key, fb_body)
                POOL.record_stat("fallbacks_openrouter")
                self._stream_or_send(status, hdrs, resp)
                return
            except Exception:
                pass

        # Fallback 2: Local Ollama
        if OLLAMA_FALLBACK_MODEL and suffix == "/chat/completions":
            try:
                payload = json.loads(body.decode("utf-8"))
                payload["model"] = OLLAMA_FALLBACK_MODEL
                fb_body = json.dumps(payload).encode("utf-8")
                status, hdrs, resp = self._attempt_upstream(OLLAMA_BASE + suffix, "", fb_body, timeout=180)
                POOL.record_stat("fallbacks_ollama")
                self._stream_or_send(status, hdrs, resp)
                return
            except Exception:
                pass

        POOL.record_stat("errors")
        code, err_body = last_err
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(err_body)))
        self.end_headers()
        self.wfile.write(err_body)


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def cmd_serve(port: int, rpm: int) -> None:
    global POOL
    POOL = KeyPool(load_nim_keys(), rpm)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    srv = ThreadingHTTPServer((DEFAULT_HOST, port), ProxyHandler)

    def _stop(_sig: int, _frame: Any) -> None:
        PID_FILE.unlink(missing_ok=True)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    print(f"nim-proxy listening on http://{DEFAULT_HOST}:{port}/v1 (keys={len(POOL.keys)}, rpm={rpm})", flush=True)
    srv.serve_forever()


_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def is_running(port: int) -> dict[str, Any] | None:
    try:
        with _NO_PROXY_OPENER.open(f"http://{DEFAULT_HOST}:{port}/health", timeout=1.5) as r:
            return json.load(r)
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="NVIDIA NIM free-tier resilience proxy")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("serve", "start", "status", "stop"):
        p = sub.add_parser(name)
        p.add_argument("--port", type=int, default=DEFAULT_PORT)
        if name in ("serve", "start"):
            p.add_argument("--rpm", type=int, default=DEFAULT_RPM)

    args = ap.parse_args()
    if args.cmd == "serve":
        cmd_serve(args.port, args.rpm)
        return 0
    if args.cmd == "start":
        if is_running(args.port):
            print(f"nim-proxy already running on port {args.port}")
            return 0
        RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
        log = LOG_FILE.open("a", encoding="utf-8")
        subprocess.Popen(
            [sys.executable, __file__, "serve", "--port", str(args.port), "--rpm", str(args.rpm)],
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        for _ in range(20):
            time.sleep(0.15)
            h = is_running(args.port)
            if h:
                print(f"nim-proxy started on http://{DEFAULT_HOST}:{args.port}/v1 (keys={h['keys']}, rpm={h['rpm_limit']})")
                return 0
        print("nim-proxy failed to start; check /tmp/opencode/nim-proxy.log", file=sys.stderr)
        return 1
    if args.cmd == "stop":
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text().strip())
                os.kill(pid, signal.SIGTERM)
                PID_FILE.unlink(missing_ok=True)
                print(f"stopped nim-proxy (pid {pid})")
                return 0
            except Exception as e:
                print(f"failed to stop: {e}", file=sys.stderr)
                return 1
        print("nim-proxy is not running")
        return 0
    if args.cmd == "status":
        try:
            with _NO_PROXY_OPENER.open(f"http://{DEFAULT_HOST}:{args.port}/stats", timeout=2.0) as r:
                print(json.dumps(json.load(r), indent=2))
                return 0
        except Exception:
            print(f"nim-proxy not running on http://{DEFAULT_HOST}:{args.port}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
