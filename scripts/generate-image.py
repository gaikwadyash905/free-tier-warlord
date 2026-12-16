#!/usr/bin/env python3
"""Generate images via NVIDIA NIM GenAI API (stdlib only, uses NVIDIA_API_KEY)."""
from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

MODELS = {
    "flux-dev": "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-dev",
    "sd3-medium": "https://ai.api.nvidia.com/v1/genai/stabilityai/stable-diffusion-3-medium",
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate an image via NVIDIA NIM")
    ap.add_argument("prompt", help="Image generation prompt")
    ap.add_argument("-o", "--out", default=".scratch/generated.png", help="Output PNG/JPG path")
    ap.add_argument("-m", "--model", choices=tuple(MODELS), default="flux-dev")
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--steps", type=int, default=25)
    args = ap.parse_args()

    key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not key:
        print("ERROR: NVIDIA_API_KEY is not set", file=sys.stderr)
        return 2

    body = json.dumps({
        "prompt": args.prompt,
        "width": args.width,
        "height": args.height,
        "steps": args.steps,
    }).encode("utf-8")
    req = urllib.request.Request(
        MODELS[args.model],
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        print(f"ERROR: HTTP {e.code}: {e.read().decode(errors='replace')[:300]}", file=sys.stderr)
        return 1

    b64 = None
    if isinstance(data.get("artifacts"), list) and data["artifacts"]:
        b64 = data["artifacts"][0].get("base64")
    elif isinstance(data.get("image"), str):
        b64 = data["image"]
    if not b64:
        print(f"ERROR: unexpected response shape: {list(data.keys())}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(b64))
    print(f"saved {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
