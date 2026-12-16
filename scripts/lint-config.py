#!/usr/bin/env python3
"""Offline structural checks for this OpenCode config (stdlib only, no API calls).
The deep schema check is scripts/validate/validate.mjs (needs `npm install` there); this is the quick one."""
import json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
errors, warnings = [], []

def strip_jsonc(s):
    out=[]; i=0; ins=False; esc=False
    while i < len(s):
        c=s[i]
        if ins:
            out.append(c); esc = (c == '\\' and not esc)
            if c == '"' and not esc: ins=False
            i+=1; continue
        if c == '"': ins=True; out.append(c); i+=1; continue
        if s.startswith('//', i):
            j=s.find('\n', i); i = len(s) if j < 0 else j; continue
        if s.startswith('/*', i):
            j=s.find('*/', i+2)
            if j < 0: raise ValueError('unclosed block comment')
            i=j+2; continue
        out.append(c); i+=1
    return re.sub(r',\s*([}\]])', r'\1', ''.join(out))

try:
    cfg = json.loads(strip_jsonc((root/'opencode.jsonc').read_text()))
except Exception as e:
    sys.exit(f'ERROR: opencode.jsonc is not valid JSONC: {e}')

# V2 schema is strict: these V1-era keys make OpenCode reject the file
for k in ('provider', 'permission', 'mcp_servers'):
    if k in cfg: errors.append(f'top-level "{k}" is a V1 key')
for name, srv in (cfg.get('mcp', {}).get('servers', {}) or {}).items():
    if 'enabled' in srv: errors.append(f'mcp server {name}: "enabled" is not a V2 key, use "disabled"')
if 'background_compaction' in (cfg.get('experimental') or {}): errors.append('experimental.background_compaction is not in the schema')

models = {f'{p}/{m}' for p, pv in cfg.get('providers', {}).items() for m in pv.get('models', {})}
servers = set(cfg.get('mcp', {}).get('servers', {}))
denied_mcps = {
    r.get('action', '')[:-2]
    for r in cfg.get('permissions', [])
    if r.get('effect') == 'deny' and r.get('resource') == '*' and str(r.get('action', '')).endswith('_*')
}
for srv_name, srv_cfg in (cfg.get('mcp', {}).get('servers', {}) or {}).items():
    if not srv_cfg.get('disabled', False) and srv_name not in denied_mcps:
        errors.append(f'mcp server "{srv_name}" is enabled without a global "{srv_name}_*" deny rule in permissions')

agents = {}
for f in sorted((root/'agents').glob('*.md')):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', f.read_text(), re.S)
    if not m: errors.append(f'{f.name}: missing frontmatter'); continue
    fm = m.group(1); agents[f.stem] = (fm, f.read_text())
    mode = re.search(r'(?m)^mode:\s*(\S+)', fm); model = re.search(r'(?m)^model:\s*(\S+)', fm)
    if not mode or mode.group(1) not in ('primary', 'subagent', 'all'): errors.append(f'{f.name}: bad mode')
    if not model: errors.append(f'{f.name}: no model')
    elif model.group(1) not in models: errors.append(f'{f.name}: model {model.group(1)} not defined in providers')
    if not re.search(r'(?m)^description:\s*\S', fm): errors.append(f'{f.name}: no description')
    if re.search(r'(?m)^(tools|permission|temperature|top_p|prompt|disable|maxSteps):', fm): errors.append(f'{f.name}: V1 frontmatter key')
    for a in re.findall(r'action:\s*"?([a-z0-9-]+)_\*', fm):
        if a not in servers: errors.append(f'{f.name}: permission {a}_* matches no MCP server')

if cfg.get('model') not in models: errors.append('default model not defined')
if cfg.get('default_agent') not in agents: errors.append('default_agent missing')

need = ['orchestrator', 'integrator', 'coder-a', 'coder-b', 'coder-c', 'coder-d', 'designer-3d', 'electronics', 'reviewer', 'tester', 'architect', 'security-tester']
for n in need:
    if n not in agents: errors.append(f'required agent missing: {n}')
if 'orchestrator' in agents:
    fm, txt = agents['orchestrator']
    allowed = set(re.findall(r'action:\s*subagent,\s*resource:\s*([a-z0-9-]+)', fm))
    for s in agents:
        if s != 'orchestrator' and s not in allowed: errors.append(f'orchestrator cannot launch {s}')
    for needle in ('ledger.py', 'BARRIER', 'wt-new.sh', 'Fan out by default', 'STATUS'):
        if needle not in txt: errors.append(f'orchestrator prompt lacks "{needle}"')
for n, (fm, txt) in agents.items():
    if n != 'orchestrator' and not re.search(r'(?m)^mode:\s*subagent', fm): errors.append(f'{n}: must be subagent')
    if n != 'orchestrator' and 'STATUS:' not in txt: errors.append(f'{n}: prompt never asks for the STATUS line the barrier waits on')
for n in ('coder-a', 'coder-b', 'coder-c', 'coder-d'):
    if n in agents and len({agents[c][1].split('---', 2)[2] for c in ('coder-a', 'coder-b', 'coder-c', 'coder-d')}) != 1:
        errors.append('coder bodies differ; they must be identical'); break
fams = {re.search(r'(?m)^model:\s*(\S+)', agents[c][0]).group(1) for c in ('coder-a', 'coder-b', 'coder-c', 'coder-d') if c in agents}
if len(fams) < 3: warnings.append('coders use fewer than 3 distinct models (less diversity)')
if 'medical' in agents and 'hosted' not in agents['medical'][1].lower(): errors.append('medical must disclose hosted inference')

for p in ('ledger.py', 'wt-new.sh', 'models.sh', 'smoke.sh', 'nim-proxy.py', 'memory.py', 'scheduler.py'):
    if not (root/'scripts'/p).exists(): errors.append(f'scripts/{p} missing')
for p in ('barrier.ts', 'guardrails.ts', 'loop-guard.ts'):
    if not (root/'plugins'/p).exists(): errors.append(f'plugins/{p} missing')
for f in (root/'commands').glob('*.md'):
    m = re.search(r'(?m)^agent:\s*(\S+)', f.read_text())
    if m and m.group(1) not in agents: errors.append(f'commands/{f.name}: agent {m.group(1)} missing')
skills = {p.parent.name for p in (root/'skills').glob('*/SKILL.md')}
for f in list((root/'agents').glob('*.md')) + list((root/'commands').glob('*.md')):
    for a, b in re.findall(r'`([a-z]+(?:-[a-z]+)+)` skill|skill `([a-z-]+)`', f.read_text()):
        if (a or b) not in skills: errors.append(f'{f.name}: missing skill {a or b}')
for f in [root/'opencode.jsonc', *(root/'agents').glob('*.md')]:
    if re.search(r'groq/|gemini/|ollama/|uncensored|step-5|llama-3\.3', f.read_text().replace('Groq', '').replace('Gemini', '')):
        errors.append(f'{f.name}: reference to a removed provider/model')

print(f'{len(agents)} agents | {len(skills)} skills | {len(list((root/"commands").glob("*.md")))} commands')
for w in warnings: print('WARN:', w)
for e in errors: print('ERROR:', e)
sys.exit(1 if errors else 0)
