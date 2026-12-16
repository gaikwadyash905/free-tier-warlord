import { Plugin } from "@opencode/plugin"
import { appendFileSync, mkdirSync, readFileSync } from "node:fs"
import { join } from "node:path"

// barrier: a safety net for the orchestrator's "do not proceed until every agent is done" rule.
//
// The primary mechanism is the protocol in agents/orchestrator.md (every launch is recorded with
// scripts/ledger.py; the orchestrator ends its turn and is woken by each agent's result).
// This plugin only enforces the part that can be enforced mechanically. While the ledger
// (.scratch/ledger.json) still lists agents as "running", the ORCHESTRATOR is denied:
//   - launching the `integrator` (it must wait for all coders), and
//   - history-changing git commands (merge, rebase, cherry-pick, reset, checkout/switch,
//     worktree remove, branch -d/-D), which belong to the integrator or to the end of the run.
// It cannot stop the model from writing a final answer early; that part is prompt-enforced.
//
// Fail-open by design: a missing/corrupt ledger, an unexpected hook shape, or any exception
// means "allow". Entries older than STALE_HOURS are ignored so a crashed agent that never
// reported cannot deadlock the run. Log: /tmp/opencode/barrier.log

const LOG_FILE = "/tmp/opencode/barrier.log"
const STALE_HOURS = 6
const GATED_GIT =
  /\bgit\s+(?:-C\s+\S+\s+)?(?:merge|rebase|cherry-pick|reset|checkout|switch|worktree\s+remove|branch\s+-[dD]\b)/

interface LedgerTask {
  agent?: string
  state?: string
  started?: string
}
interface Ledger {
  tasks?: Record<string, LedgerTask>
}

function log(line: string): void {
  try {
    mkdirSync("/tmp/opencode", { recursive: true, mode: 0o700 })
    appendFileSync(LOG_FILE, `${new Date().toISOString()} ${line}\n`, { mode: 0o600 })
  } catch {
    /* never throw from logging */
  }
}

/** Project root = the checkout that owns .scratch/, even when the session runs inside a worktree. */
export function projectRoot(directory: string): string {
  const i = directory.indexOf("/.scratch/wt/")
  return i >= 0 ? directory.slice(0, i) : directory
}

/** Ids of tasks that are still running (not terminal, not stale). Returns [] on any problem. */
export function runningTasks(root: string, nowMs: number = Date.now()): string[] {
  try {
    const ledger = JSON.parse(readFileSync(join(root, ".scratch", "ledger.json"), "utf8")) as Ledger
    const out: string[] = []
    for (const [id, t] of Object.entries(ledger.tasks ?? {})) {
      if (t.state !== "running") continue
      const started = t.started ? Date.parse(t.started) : NaN
      if (Number.isFinite(started) && nowMs - started > STALE_HOURS * 3600_000) continue
      out.push(id)
    }
    return out
  } catch {
    return []
  }
}

/** Pure decision function (unit-tested): returns a denial message, or undefined to allow. */
export function decide(
  agent: string | undefined,
  action: string,
  resources: ReadonlyArray<string>,
  running: ReadonlyArray<string>,
): string | undefined {
  if (agent !== "orchestrator" || running.length === 0) return undefined
  const list = running.join(", ")
  const how =
    "End your turn without doing anything else; each agent wakes you when it finishes. " +
    "If one is truly dead, mark it with: python3 ~/.config/opencode/scripts/ledger.py done <id> --state failed --note <why>"
  if (action === "subagent" && resources.includes("integrator"))
    return `[barrier] integrator cannot start: still running -> ${list}. ${how}`
  if (action === "shell" && resources.some((r) => GATED_GIT.test(r)))
    return `[barrier] merge/branch-changing git is blocked: still running -> ${list}. ${how}`
  return undefined
}

export default Plugin.define({
  id: "barrier",
  async setup(ctx) {
    const root = projectRoot(String(ctx.location.directory))
    try {
      await ctx.permission.hook("evaluate", (event) => {
        try {
          const msg = decide(event.agent as string | undefined, event.action, event.resources, runningTasks(root))
          if (msg) {
            event.effect = "deny"
            event.message = msg
            log(`${event.sessionID} DENY ${event.action} ${event.resources.join(" | ").slice(0, 160)}`)
          }
        } catch (err) {
          log(`handler error (ignored): ${String(err)}`)
        }
      })
      log(`barrier hook registered (root ${root})`)
    } catch (err) {
      log(`permission hook not available (barrier is prompt-only): ${String(err)}`)
    }
  },
})
