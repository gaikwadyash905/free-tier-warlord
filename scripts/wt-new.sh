#!/usr/bin/env bash
# Create an isolated git worktree + branch for one coding agent.
#   wt-new.sh <task> [base-branch]          -> .scratch/wt/<task>  on branch agent/<task>
#   wt-new.sh --integration <goal> [base]   -> .scratch/wt/integration-<goal> on agent/integration-<goal>
# Prints the absolute worktree path on the last line. Never pushes. Safe to re-run (idempotent).
set -euo pipefail

if [[ "${1:-}" == "--integration" ]]; then
  shift; kind=integration
else
  kind=task
fi
name="${1:-}"; base="${2:-}"
if [[ -z "$name" || ! "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
  echo "usage: wt-new.sh [--integration] <name> [base-branch]   (name: letters, digits, . _ -)" >&2; exit 2
fi

root="$(git rev-parse --path-format=absolute --git-common-dir)"; root="$(dirname "$root")"
cd "$root"
if [[ -z "$base" ]]; then
  base="$(git branch --show-current)"
  [[ -n "$base" ]] || { echo "detached HEAD: pass a base branch explicitly" >&2; exit 2; }
fi
git rev-parse --verify --quiet "$base^{commit}" >/dev/null || { echo "base '$base' not found" >&2; exit 2; }

# .scratch/ must never be committed
if ! git check-ignore -q .scratch/x 2>/dev/null; then
  mkdir -p .git/info; echo '.scratch/' >> .git/info/exclude
fi

if [[ $kind == integration ]]; then branch="agent/integration-$name"; dir=".scratch/wt/integration-$name"
else branch="agent/$name"; dir=".scratch/wt/$name"; fi

if [[ -d "$dir" ]]; then
  echo "exists: $dir (branch $(git -C "$dir" branch --show-current))" >&2
elif git rev-parse --verify --quiet "refs/heads/$branch" >/dev/null; then
  git worktree add "$dir" "$branch" >&2          # branch exists, worktree was removed
else
  git worktree add "$dir" -b "$branch" "$base" >&2
fi

if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "NOTE: $root has uncommitted changes; the worktree starts from the last commit of '$base' and cannot see them." >&2
fi
echo "$root/$dir"
