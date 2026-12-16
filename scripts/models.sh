#!/usr/bin/env bash
# Model inventory and a real tool-calling probe (no opencode needed, needs NVIDIA_API_KEY).
#   models.sh list            agent -> model table
#   models.sh check [model..] ask each model to call a tool; PASS only if it returns a tool call
#   models.sh use FROM TO     replace a model id in agents/*.md and opencode.jsonc (e.g. after a FAIL)
#   models.sh proxy on|off|status  route NVIDIA NIM through local scripts/nim-proxy.py (429 backoff + key rotation + fallback)
# `check` sends 1 small request per model, 3 s apart, to stay well under the shared ~40 requests/minute.
# Exit codes: 0 all pass, 1 some failed, 2 usage/setup problem. A 429 is reported as RATE-LIMITED, not FAIL.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT" || exit 2

models_in_use() {
  { grep -hE '^model: ' agents/*.md | sed 's/^model: //'
    python3 - <<'PY'
import re,json,sys
s=open("opencode.jsonc").read()
m=re.search(r'(?m)^\s*"model"\s*:\s*"([^"]+)"',s)
print(m.group(1) if m else "")
PY
  } | grep -v '^$' | sort -u
}

probe() {  # probe <provider/model>; prints PASS | FAIL (reason) | RATE-LIMITED | SKIP (reason)
  python3 - "$1" <<'PY'
import json, os, re, sys, time, urllib.request, urllib.error
key = sys.argv[1]
prov, _, mkey = key.partition("/")
s = open("opencode.jsonc").read()
# strip // and /* */ comments outside strings, and trailing commas
out=[];i=0;ins=False;esc=False
while i<len(s):
    c=s[i]
    if ins:
        out.append(c); esc = (c=="\\" and not esc)
        if c=='"' and not esc: ins=False
        i+=1; continue
    if c=='"': ins=True; out.append(c); i+=1; continue
    if s.startswith("//",i): j=s.find("\n",i); i=len(s) if j<0 else j; continue
    if s.startswith("/*",i): i=s.find("*/",i+2)+2; continue
    out.append(c); i+=1
cfg=json.loads(re.sub(r",\s*([}\]])",r"\1","".join(out)))
p=cfg["providers"].get(prov)
if not p or mkey not in p.get("models",{}): print("FAIL (not defined in opencode.jsonc)"); sys.exit()
base=(p.get("settings") or {}).get("baseURL") or {"openrouter":"https://openrouter.ai/api/v1"}.get(prov)
if not base: print("SKIP (no baseURL in config)"); sys.exit()
env=(p.get("env") or [""])[0]; token=os.environ.get(env,"")
if not token: print(f"SKIP ({env} not set)"); sys.exit()
body={"model":p["models"][mkey].get("modelID",mkey),"max_tokens":400,"temperature":0,
 "messages":[{"role":"user","content":"Call the function record_check with value 'ok'. Do not answer in text."}],
 "tools":[{"type":"function","function":{"name":"record_check","description":"Record a check value",
   "parameters":{"type":"object","properties":{"value":{"type":"string"}},"required":["value"]}}}],
 "tool_choice":"auto"}
req=urllib.request.Request(base.rstrip("/")+"/chat/completions",json.dumps(body).encode(),
  {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
try:
    with urllib.request.urlopen(req,timeout=180) as r: d=json.load(r)
except urllib.error.HTTPError as e:
    print("RATE-LIMITED" if e.code==429 else f"FAIL (HTTP {e.code}: {e.read()[:120].decode(errors='replace')})"); sys.exit()
except Exception as e:
    print(f"FAIL ({type(e).__name__}: {e})"); sys.exit()
msg=(d.get("choices") or [{}])[0].get("message",{})
tc=msg.get("tool_calls") or []
print("PASS" if tc and tc[0].get("function",{}).get("name")=="record_check" else "FAIL (no tool call returned; this model cannot drive an agent)")
PY
}

replace_everywhere() {
  local from="$1" to="$2" n=0 f
  for f in agents/*.md opencode.jsonc; do
    if grep -qF "$from" "$f"; then sed -i "s|$from|$to|g" "$f"; echo "  $f: $from -> $to"; n=$((n+1)); fi
  done
  [ "$n" -gt 0 ] || echo "  nothing to replace for $from"
}

case "${1:-list}" in
  list)
    printf '%-18s %s\n' AGENT MODEL
    for f in agents/*.md; do printf '%-18s %s\n' "$(basename "$f" .md)" "$(sed -n 's/^model: //p' "$f" | head -1)"; done
    printf '%-18s %s\n' "(default)" "$(sed -n 's/^  "model": "\([^"]*\)".*/\1/p' opencode.jsonc | head -1)" ;;
  check)
    shift; list=("$@"); [ ${#list[@]} -gt 0 ] || mapfile -t list < <(models_in_use)
    failed=0
    for m in "${list[@]}"; do
      printf 'Testing %-34s ' "$m"; r="$(probe "$m")"; echo "$r"
      case "$r" in PASS) ;; SKIP*) ;; *) failed=$((failed+1));; esac
      sleep 3
    done
    [ "$failed" -eq 0 ] || { echo; echo "$failed model(s) failed. Replace one with: scripts/models.sh use FROM TO"; exit 1; } ;;
  use)
    shift; [ $# -eq 2 ] || { echo 'usage: models.sh use FROM TO'; exit 2; }
    replace_everywhere "$1" "$2" ;;
  proxy)
    shift
    case "${1:-status}" in
      on)
        python3 "$ROOT/scripts/nim-proxy.py" start || exit 1
        sed -i 's|"baseURL": "https://integrate.api.nvidia.com/v1"|"baseURL": "http://127.0.0.1:11435/v1"|g' opencode.jsonc
        echo "opencode.jsonc -> http://127.0.0.1:11435/v1" ;;
      off)
        sed -i 's|"baseURL": "http://127.0.0.1:11435/v1"|"baseURL": "https://integrate.api.nvidia.com/v1"|g' opencode.jsonc
        python3 "$ROOT/scripts/nim-proxy.py" stop
        echo "opencode.jsonc -> https://integrate.api.nvidia.com/v1" ;;
      status)
        python3 "$ROOT/scripts/nim-proxy.py" status ;;
      *) echo 'usage: models.sh proxy {on|off|status}'; exit 2 ;;
    esac ;;
  *) echo 'usage: models.sh {list|check [model ...]|use FROM TO|proxy {on|off|status}}'; exit 2 ;;
esac
