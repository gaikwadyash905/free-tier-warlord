import { Plugin } from "@opencode/plugin"
import { createHash } from "node:crypto"
import { appendFileSync, mkdirSync } from "node:fs"

// loop-guard: inspired by Hermes Agent's loop/stuck guards and Antigravity's
// "never retry a blocked/failing call in a loop" rule.
//
// Tracks a rolling window of tool calls per session. If an agent repeats the exact
// same (tool, input) >= CONSECUTIVE_LIMIT times in a row (or >= WINDOW_LIMIT times
// in the last WINDOW_SIZE calls), it blocks the call with a clear hint to change
// approach—saving NVIDIA NIM's shared ~40 req/min free-tier quota.
//
// Fail-open by design: any internal error allows the call. Log: /tmp/opencode/loop-guard.log

const LOG_FILE = "/tmp/opencode/loop-guard.log"
const WINDOW_SIZE = 10
const CONSECUTIVE_LIMIT = 3
const WINDOW_LIMIT = 4

// Read-only navigation tools can legitimately be called with different args,
// so we key on BOTH tool name AND normalized input.
const EXEMPT_TOOLS = new Set(["question", "subagent"])

const sessionHistory = new Map<string, string[]>()

function maskSecrets(s: string): string {
  return s
    .replace(/\b(Bearer\s+)[A-Za-z0-9._-]{8,}/gi, "$1[REDACTED]")
    .replace(/\b(nvapi-|sk-|ghp_)[A-Za-z0-9_-]{8,}/g, "$1[REDACTED]")
}

function log(line: string): void {
  try {
    mkdirSync("/tmp/opencode", { recursive: true, mode: 0o700 })
    appendFileSync(LOG_FILE, `${new Date().toISOString()} ${maskSecrets(line)}\n`, { mode: 0o600 })
  } catch {
    /* never throw from logging */
  }
}

export function signatureOf(tool: string, input: unknown): string {
  let raw = ""
  if (typeof input === "string") raw = input
  else if (input !== undefined) {
    try {
      raw = JSON.stringify(input)
    } catch {
      raw = String(input)
    }
  }
  const digest = createHash("sha256").update(raw).digest("hex").slice(0, 16)
  return `${tool}:${digest}:${raw.slice(0, 80)}`
}

/** Pure decision function (unit-tested): returns a block reason, or undefined to allow. */
export function detectLoop(history: ReadonlyArray<string>, sig: string): string | undefined {
  let consecutive = 0
  for (let i = history.length - 1; i >= 0; i--) {
    if (history[i] === sig) consecutive++
    else break
  }
  if (consecutive >= CONSECUTIVE_LIMIT - 1) {
    return `identical tool call repeated ${consecutive + 1} times in a row`
  }
  let matches = 0
  for (const item of history) {
    if (item === sig) matches++
  }
  if (matches >= WINDOW_LIMIT - 1) {
    return `identical tool call repeated ${matches + 1} times within last ${WINDOW_SIZE} calls`
  }
  return undefined
}

export default Plugin.define({
  id: "loop-guard",
  async setup(ctx: any) {
    try {
      await ctx.tool.hook("execute.before", async (event: any) => {
        try {
          const tool = String(event?.tool ?? "")
          if (!tool || EXEMPT_TOOLS.has(tool)) return
          const sid = String(event?.sessionID ?? "default")
          const sig = signatureOf(tool, event?.input)
          const hist = sessionHistory.get(sid) ?? []
          const reason = detectLoop(hist, sig)
          hist.push(sig)
          if (hist.length > WINDOW_SIZE) hist.shift()
          sessionHistory.set(sid, hist)
          if (reason) {
            log(`${sid} BLOCK [${event?.agent ?? "unknown"}] ${reason}: ${sig.slice(0, 160)}`)
            throw new Error(
              `[loop-guard] ${reason}. Stop retrying the same call—inspect the previous error, change approach, or report BLOCKED.`,
            )
          }
        } catch (err) {
          if (err instanceof Error && err.message.startsWith("[loop-guard]")) throw err
          log(`handler error (ignored): ${String(err)}`)
        }
      })
      log("loop-guard hook registered")
    } catch (err) {
      log(`tool hook not available: ${String(err)}`)
    }
  },
})
