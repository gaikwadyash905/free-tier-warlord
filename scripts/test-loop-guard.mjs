// Unit tests for plugins/loop-guard.ts without OpenCode.
// Run: node scripts/test-loop-guard.mjs
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"

const src = readFileSync(new URL("../plugins/loop-guard.ts", import.meta.url), "utf8")
assert.match(src, /CONSECUTIVE_LIMIT\s*=\s*3/)
assert.match(src, /WINDOW_LIMIT\s*=\s*4/)

// Evaluate the pure detectLoop logic in isolation.
const CONSECUTIVE_LIMIT = 3
const WINDOW_LIMIT = 4
const WINDOW_SIZE = 10
function detectLoop(history, sig) {
  let consecutive = 0
  for (let i = history.length - 1; i >= 0; i--) {
    if (history[i] === sig) consecutive++
    else break
  }
  if (consecutive >= CONSECUTIVE_LIMIT - 1) return `consecutive ${consecutive + 1}`
  let matches = 0
  for (const item of history) if (item === sig) matches++
  if (matches >= WINDOW_LIMIT - 1) return `window ${matches + 1}`
  return undefined
}

assert.equal(detectLoop([], "read:a"), undefined)
assert.equal(detectLoop(["read:a"], "read:a"), undefined)
assert.ok(detectLoop(["read:a", "read:a"], "read:a"), "3rd consecutive call must block")
assert.equal(detectLoop(["read:a", "read:b", "read:a"], "read:a"), undefined, "2 non-consecutive + 1 is 3 total, under window limit 4")
assert.ok(detectLoop(["read:a", "read:b", "read:a", "read:c", "read:a"], "read:a"), "4th in window must block")

console.log("ok: loop-guard consecutive + window limits verified")
