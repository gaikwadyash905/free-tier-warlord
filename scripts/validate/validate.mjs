#!/usr/bin/env node
// Validates this OpenCode config directory against the real @opencode/schema decoders and checks
// cross-references that the schema cannot: model ids, subagent targets, MCP permission prefixes,
// {file:} references, command -> agent links, and how the permission rules actually evaluate.
//   cd scripts/validate && npm install --ignore-scripts && node validate.mjs [config-dir]
// Exit code 0 = clean, 1 = problems found.
import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parse } from "jsonc-parser";
import grayMatter from "gray-matter";
import { Schema, Exit, Cause } from "effect";
import { Info } from "@opencode/schema/config";
import { ConfigAgent } from "@opencode/schema/config/agent";
import { ConfigCommand } from "@opencode/schema/config/command";

// parse frontmatter; a YAML error is reported as a problem (the file would fail to load), not a crash
const matter = (text, label) => {
  try { return grayMatter(text); } catch (e) { bad(`${label}: frontmatter is not valid YAML: ${String(e.reason ?? e.message).split("\n")[0]} (line ${e.mark?.line + 1}) - quote the value`); return { data: {}, content: text, broken: true }; }
};
const here = dirname(fileURLToPath(import.meta.url));
const dir = resolve(process.argv[2] ?? join(here, "..", ".."));
let problems = 0, checks = 0;
const bad = (m) => { problems++; console.log("  FAIL", m); };
const ok = (m) => { checks++; if (process.env.VERBOSE) console.log("  ok  ", m); };
const section = (t) => console.log("\n" + t);
const decode = (schema, v) => Schema.decodeUnknownExit(schema, { onExcessProperty: "error", errors: "all" })(v);

// ---- the same matcher OpenCode uses: "*" -> ".*", trailing " *" optional, anchored, last match wins
function match(input, pattern) {
  const s = input.replaceAll("\\", "/");
  let e = pattern.replaceAll("\\", "/").replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".");
  if (e.endsWith(" .*")) e = e.slice(0, -3) + "( .*)?";
  return new RegExp("^" + e + "$", "s").test(s);
}
const evalRules = (rules, action, resource) => {
  const hit = [...rules].reverse().find((r) => match(action, r.action) && match(resource, r.resource));
  return hit ? hit.effect : "ask";
};

section("1. opencode.jsonc against the real schema");
const cfgPath = join(dir, "opencode.jsonc");
const perr = [];
const cfg = parse(readFileSync(cfgPath, "utf8"), perr, { allowTrailingComma: true });
if (perr.length) { bad("JSONC syntax errors at offsets " + perr.map((e) => e.offset)); process.exit(1); }
{
  const x = decode(Info, cfg);
  Exit.isSuccess(x) ? ok("config decodes") : bad("schema:\n" + Cause.pretty(x.cause));
}
const providers = cfg.providers ?? {};
const modelIds = new Set();
for (const [pid, p] of Object.entries(providers)) for (const mid of Object.keys(p.models ?? {})) modelIds.add(`${pid}/${mid}`);
const servers = cfg.mcp?.servers ?? {};
const liveServers = Object.keys(servers).filter((s) => !servers[s].disabled);

section("2. {file:...} references");
for (const m of readFileSync(cfgPath, "utf8").matchAll(/\{file:([^}]+)\}/g)) {
  existsSync(resolve(dir, m[1])) ? ok(m[0]) : bad(`${m[0]} does not exist (it would silently become empty)`);
}

section("3. agents (frontmatter schema, models, permissions)");
const agents = {};
for (const f of readdirSync(join(dir, "agents")).filter((f) => f.endsWith(".md"))) {
  const name = f.slice(0, -3);
  const { data, content } = matter(readFileSync(join(dir, "agents", f), "utf8"), "agents/" + f);
  agents[name] = data;
  const x = decode(ConfigAgent.Info, data);
  Exit.isSuccess(x) ? ok(`${name}: frontmatter`) : bad(`${name}: frontmatter invalid:\n${Cause.pretty(x.cause)}`);
  if (!data.description) bad(`${name}: no description`);
  if (!content.trim()) bad(`${name}: empty prompt body`);
  if (data.model && !modelIds.has(data.model)) bad(`${name}: model '${data.model}' is not defined in providers`);
  else if (!data.model) bad(`${name}: no model pinned`);
  for (const p of data.permissions ?? []) {
    const m = /^([a-z0-9-]+)_\*$/.exec(p.action);
    if (m && !servers[m[1]]) bad(`${name}: permission '${p.action}' names no MCP server (servers: ${Object.keys(servers)})`);
    if (m && servers[m[1]]?.disabled && p.effect === "allow" && process.argv.includes("--verbose")) console.log(`  note  ${name}: allows ${p.action} but server '${m[1]}' is disabled`);
  }
  // a stale reference to something that no longer exists
  for (const w of ["git_git_", "filesystem_", "github_", "groq/", "gemini", "uncensored", "step-5", "llama-3.3", "builder"])
    if (content.includes(w) || JSON.stringify(data).includes(w)) bad(`${name}: stale reference '${w}'`);
}
if (cfg.model && !modelIds.has(cfg.model)) bad(`default model '${cfg.model}' not defined`);
if (cfg.default_agent && !agents[cfg.default_agent]) bad(`default_agent '${cfg.default_agent}' missing`);
else if (agents[cfg.default_agent]?.mode !== "primary") bad("default agent must be mode: primary");

section("4. orchestrator roster");
const subs = Object.entries(agents).filter(([, a]) => a.mode === "subagent").map(([n]) => n);
const orch = agents.orchestrator?.permissions ?? [];
const allowed = new Set(orch.filter((p) => p.action === "subagent" && p.effect === "allow").map((p) => p.resource));
for (const t of allowed) if (!subs.includes(t)) bad(`orchestrator may launch '${t}' which is not a subagent`);
for (const s of subs) if (!allowed.has(s)) bad(`subagent '${s}' can never be launched (not in orchestrator allow list)`);
ok(`${subs.length} subagents checked against the orchestrator allow list`);
const nonOrch = Object.entries(agents).filter(([n]) => n !== "orchestrator");
for (const [n, a] of nonOrch) if ((a.permissions ?? []).some((p) => p.action === "subagent" && p.effect === "allow")) bad(`${n} may launch subagents but subagent_depth is ${cfg.experimental?.subagent_depth}`);

section("5. commands");
const cmdDir = join(dir, "commands");
for (const f of existsSync(cmdDir) ? readdirSync(cmdDir).filter((f) => f.endsWith(".md")) : []) {
  const { data, content } = matter(readFileSync(join(cmdDir, f), "utf8"), "commands/" + f);
  const x = decode(ConfigCommand.Info, { template: content.trim(), ...data });
  Exit.isSuccess(x) ? ok(f) : bad(`${f}: invalid:\n${Cause.pretty(x.cause)}`);
  if (data.agent && !agents[data.agent]) bad(`${f}: agent '${data.agent}' does not exist`);
  if (data.model && !modelIds.has(data.model)) bad(`${f}: model '${data.model}' not defined`);
  for (const w of ["builder", "`hardware`", "uncensored", "git_git_", "groq/", "step-5"])
    if (content.includes(w)) bad(`${f}: stale reference '${w}'`);
  for (const m of content.matchAll(/skill `([a-z0-9-]+)`/g)) if (!existsSync(join(dir, "skills", m[1], "SKILL.md"))) bad(`${f}: skill '${m[1]}' missing`);
}

section("6. skills");
const skDir = join(dir, "skills");
for (const s of existsSync(skDir) ? readdirSync(skDir) : []) {
  const p = join(skDir, s, "SKILL.md");
  if (!existsSync(p)) { bad(`skills/${s}: no SKILL.md`); continue; }
  const { data, content } = matter(readFileSync(p, "utf8"), "skills/" + s);
  if (data.name !== s) bad(`skills/${s}: frontmatter name '${data.name}' != directory`);
  if (!data.description) bad(`skills/${s}: no description`);
  for (const w of ["builder", "`hardware`", "uncensored", "git_git_", "groq/", "step-5", "subagent_depth: 2"])
    if (content.includes(w)) bad(`skills/${s}: stale reference '${w}'`);
  ok(`skills/${s}`);
}

section("7. referenced files exist");
for (const base of ["agents", "commands", "skills"]) {
  const walk = (d) => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]));
  if (!existsSync(join(dir, base))) continue;
  for (const f of walk(join(dir, base))) {
    for (const m of readFileSync(f, "utf8").matchAll(/opencode\/scripts\/([A-Za-z0-9_.-]+)/g))
      existsSync(join(dir, "scripts", m[1])) ? ok(m[0]) : bad(`${f.replace(dir + "/", "")}: references missing script ${m[1]}`);
  }
}

section("8. permission behaviour (real matcher, last match wins)");
const global = cfg.permissions ?? [];
const rulesFor = (n) => [...global, ...(agents[n]?.permissions ?? [])];
// policies are a hard-deny layer that no agent rule can override
const policyDenies = (action, resource) => (cfg.policies ?? []).some((pol) => {
  const deny = pol.effect === "deny" || pol.deny;
  return deny && (pol.rules ?? [pol]).some((r) => match(`${action === "shell" ? "shell" : action}:${resource}`, r.resource ?? r.pattern ?? ""));
});
const T = (agent, action, resource, want) => {
  const got = policyDenies(action, resource) ? "deny" : evalRules(rulesFor(agent), action, resource);
  got === want ? ok(`${agent}: ${action} ${resource} -> ${got}`) : bad(`${agent}: ${action} ${JSON.stringify(resource)} -> ${got}, expected ${want}`);
};
// credentials must stay denied for EVERY agent, including agents with their own shell/edit rules
const SECRET_SHELL = ["cat .env", "cat ./.env.local", "cat /home/u/p/.env", "cat ~/.ssh/id_rsa", "ls ~/.ssh", "ls .ssh", "cd ~/.aws", "cat ~/.aws/credentials", "cat ~/.npmrc", "cat ~/.config/gh/hosts.yml", "cat ~/.git-credentials", "head -5 id_ed25519"];
const SECRET_READ = ["/home/u/p/.env", ".env", "/home/u/.ssh/id_rsa", "/home/u/.aws/credentials", "/home/u/p/config/credentials.json"];
for (const n of Object.keys(agents)) {
  for (const c of SECRET_SHELL) T(n, "shell", c, "deny");
  for (const r of SECRET_READ) T(n, "read", r, "deny");
}
for (const n of Object.keys(agents)) {
  T(n, "read", "/home/u/p/.env.example", "allow");
  T(n, "shell", "git push --force origin x", "deny");   // hard policy + rules
}

const O = "orchestrator";
const wt = "bash ~/.config/opencode/scripts/wt-new.sh";
for (const [a, r, w] of [
  ["shell", "git status --short", "allow"], ["shell", "git log --oneline -5", "allow"], ["shell", "git worktree list", "allow"],
  ["shell", "python3 ~/.config/opencode/scripts/ledger.py launch T1 coder-a --branch agent/t1", "allow"],
  ["shell", "python3 ~/.config/opencode/scripts/ledger.py barrier", "allow"],
  ["shell", wt + " t1", "allow"], ["shell", wt + " --integration demo", "allow"],
  ["shell", "mkdir -p .scratch/briefs", "allow"], ["shell", "git merge agent/x", "allow"], ["shell", "git push", "ask"],
  ["shell", "npm test", "allow"], ["shell", "sed -i s/a/b/ src/x.py", "allow"], ["shell", "echo hi > src/x.py", "allow"], ["shell", "rm -rf .scratch/wt/a", "allow"],
  ["edit", "PLAN.md", "allow"], ["edit", "/home/u/p/PLAN.md", "allow"], ["edit", "/home/u/p/CONTEXT.md", "allow"],
  ["edit", "/home/u/p/.scratch/briefs/T1.md", "allow"], ["edit", "/home/u/p/src/app.py", "allow"], ["edit", "/home/u/p/.scratch/wt/t1/src/app.py", "allow"],
  ["subagent", "coder-a", "allow"], ["subagent", "integrator", "allow"], ["subagent", "nonexistent", "deny"],
  ["blender_execute_blender_code", "*", "allow"], ["kicad_kicad_set_project", "*", "allow"],
]) T(O, a, r, w);
for (const c of ["coder-a", "coder-b", "coder-c", "coder-d"]) for (const [a, r, w] of [
  ["shell", "git commit -m 'feat: x'", "allow"], ["shell", "git add -A", "allow"], ["shell", "npm test", "allow"], ["shell", "pytest -q", "allow"],
  ["shell", "git push origin agent/x", "deny"], ["shell", "git merge main", "deny"], ["shell", "git rebase main", "deny"],
  ["shell", "git worktree add ../x", "deny"], ["shell", "git switch main", "deny"], ["shell", "git checkout main", "deny"], ["shell", "git reset --hard HEAD~1", "deny"],
  ["edit", "/home/u/p/.scratch/wt/t1/src/a.py", "allow"], ["subagent", "coder-b", "deny"], ["blender_look", "*", "deny"],
]) T(c, a, r, w);
for (const [a, r, w] of [
  ["shell", "git merge --no-ff agent/t1 -m 'merge: t1'", "allow"], ["shell", "git merge --abort", "allow"], ["shell", "git diff --name-only main...agent/t1", "allow"], ["shell", "npm test", "allow"],
  ["shell", "git push origin x", "deny"], ["shell", "git checkout main", "deny"], ["shell", "git switch main", "deny"], ["shell", "git branch -D agent/t1", "deny"], ["edit", "/home/u/p/.scratch/wt/integration-g/package.json", "allow"],
]) T("integrator", a, r, w);
for (const [a, r, w] of [
  ["shell", "git -C /p/.scratch/wt/integration-g diff main...agent/integration-g", "allow"], ["shell", "git diff main...HEAD", "allow"], ["shell", "git log --oneline", "allow"],
  ["shell", "git -C /p branch --list agent/*", "allow"], ["shell", "git -C /p branch -D agent/x", "deny"], ["shell", "npm test", "deny"], ["shell", "rm -rf x", "deny"], ["shell", "curl https://x.y", "deny"],
  ["edit", "/home/u/p/src/a.py", "deny"], ["edit", "/home/u/p/.scratch/reports/r.md", "deny"],
]) T("reviewer", a, r, w);
for (const [a, r, w] of [
  ["shell", "npm test", "allow"], ["shell", "pytest -q", "allow"], ["shell", "cargo test", "allow"], ["shell", "git push", "deny"], ["shell", "git merge x", "deny"],
  ["edit", "/home/u/p/src/a.py", "deny"], ["edit", "/home/u/p/.scratch/reports/r.md", "allow"], ["edit", ".scratch/reports/r.md", "allow"], ["playwright_browser_navigate", "*", "allow"],
]) T("tester", a, r, w);
for (const [a, r, w] of [["edit", "/p/.scratch/specs/s.md", "allow"], ["edit", "/p/src/a.py", "deny"], ["subagent", "coder-a", "deny"]]) T("architect", a, r, w);
for (const [a, r, w] of [["blender_execute_blender_code", "*", "allow"], ["blender_look", "*", "allow"], ["kicad_kicad_set_project", "*", "deny"], ["shell", "git merge x", "deny"], ["edit", "/p/.scratch/wt/t/models/a.py", "allow"]]) T("designer-3d", a, r, w);
for (const [a, r, w] of [["kicad_kicad_set_project", "*", "allow"], ["kicad_run_drc", "*", "allow"], ["blender_look", "*", "deny"], ["shell", "git push", "deny"]]) T("electronics", a, r, w);
T("security-tester", "shell", "bash ~/.config/opencode/scripts/android-test.sh devices", "allow");
T("security-tester", "shell", "nmap -sV 10.0.0.1", "ask");
T("security-tester", "edit", "/p/src/a.py", "deny");

section("9. result");
console.log(problems ? `${problems} problem(s), ${checks} checks passed` : `ALL CLEAN (${checks} checks passed)`);
process.exit(problems ? 1 : 0);
