#!/usr/bin/env bash
# Offline checks, no API key: config lint, guardrail rules, ledger + worktree + barrier self-test, redaction.
#   scripts/smoke.sh            quick checks
#   scripts/smoke.sh --live     also run models.sh check (real tool-call probe, needs NVIDIA_API_KEY)
# For the full schema validation see scripts/validate/ (npm install --ignore-scripts, then node validate.mjs).
set -u
CFG="$(cd "$(dirname "$0")/.." && pwd)"; cd "$CFG" || exit 2
fail=0
step() { printf '\n== %s\n' "$1"; shift; "$@" || { echo "FAILED: $1"; fail=1; }; }

selftest_orchestration() {
  local t; t="$(mktemp -d)"; ( set -e
    cd "$t"; git init -q -b main; git config user.email t@t; git config user.name t
    echo x > a.txt; git add .; git commit -qm init
    L="python3 $CFG/scripts/ledger.py"
    W1="$(bash "$CFG/scripts/wt-new.sh" feat-a 2>/dev/null)"; W2="$(bash "$CFG/scripts/wt-new.sh" feat-b 2>/dev/null)"
    bash "$CFG/scripts/wt-new.sh" --integration demo >/dev/null 2>&1
    [ -d "$W1" ] && [ -d "$W2" ] && [ "$(git -C "$W1" branch --show-current)" = agent/feat-a ] || exit 1
    [ -z "$(git status --porcelain)" ] || exit 1                          # .scratch is ignored
    $L launch a coder-a >/dev/null; $L launch b coder-b >/dev/null
    $L launch a coder-a >/dev/null 2>&1 && exit 1                         # duplicate must be refused
    $L barrier >/dev/null && exit 1                                       # must be closed while running
    $L done a >/dev/null; $L barrier >/dev/null && exit 1                 # one done is not enough
    ( cd "$W2" && $L done b >/dev/null )                                  # works from inside a worktree
    $L barrier | grep -q 'BARRIER OPEN' || exit 1
  ); local rc=$?; rm -rf "$t"; return $rc
}

step "config lint"             python3 scripts/lint-config.py
step "guardrail rules"         node scripts/test-guardrails.mjs
step "loop-guard rules"        node scripts/test-loop-guard.mjs
step "nim-proxy + memory + scheduler" python3 scripts/test-nim-proxy.py
step "worktrees + ledger barrier" selftest_orchestration
t="$(mktemp -d)"
printf 'Patient Name: Test Person\nDOB: 01/02/1990\nMobile: +91 98765 43210\nHemoglobin 9.1 g/dL (13.0-17.0) LOW\nSeen by Dr. Jane Roe on 5 Nov 2026\n' > "$t/in.txt"
step "redaction" bash -c "python3 scripts/redact.py $t/in.txt $t/out.txt >/dev/null && ! grep -qE 'Test Person|98765|Jane|1990' $t/out.txt && grep -q '13.0-17.0' $t/out.txt && echo ok: identifiers removed, ranges kept"
[ -d scripts/validate/node_modules ] && step "schema validation" node scripts/validate/validate.mjs "$CFG" \
  || echo "(skipped schema validation: run 'npm install --ignore-scripts' in scripts/validate first)"
[ "${1:-}" = "--live" ] && step "models (live tool-call probe)" bash scripts/models.sh check
echo; [ $fail -eq 0 ] && echo "ALL PASSED" || echo "SOMETHING FAILED"; exit $fail
