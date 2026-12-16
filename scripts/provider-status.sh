#!/usr/bin/env bash
# Provider overview. Sends no inference requests and never prints API keys.
set -euo pipefail
echo "Provider status (no inference, no quota used)"; echo "---------------------------------------------"
show(){ printf '%-14s %s\n' "$1" "$2"; }
[[ -n "${NVIDIA_API_KEY:-}" ]] && show "NVIDIA NIM" "NVIDIA_API_KEY is set (all agents use it; ~40 requests/minute shared)" || show "NVIDIA NIM" "NVIDIA_API_KEY NOT set: no agent will work. Get a key at https://build.nvidia.com/"
if [[ -n "${OPENROUTER_API_KEY:-}" ]]; then
  data="$(curl -fsS --max-time 10 https://openrouter.ai/api/v1/key -H "Authorization: Bearer ${OPENROUTER_API_KEY}" 2>/dev/null || true)"
  if [[ -n "$data" ]] && command -v jq >/dev/null; then
    show "OpenRouter" "usage=$(jq -r '.data.usage // "unknown"' <<<"$data") limit=$(jq -r '.data.limit // "unknown"' <<<"$data") (manual fallback only)"
  else show "OpenRouter" "key set; endpoint unavailable or jq missing"; fi
else show "OpenRouter" "OPENROUTER_API_KEY not set (optional manual fallback)"; fi
printf '\n%s\n' "Quota for NIM is shown in your account at https://build.nvidia.com/ (credits, rate limit)." \
  "Tool-calling check of every model in use (uses ~1 request each): scripts/models.sh check"
