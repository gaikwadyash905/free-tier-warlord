# Model routing

Everything runs on **NVIDIA NIM's free trial** through one API key. Seven models, picked per role and from different families so reviewers do not share blind spots with the coders. Model ids were taken from NIM's own catalogue on 2026-11-27; catalogue presence does not prove tool calling works on your account, so run `scripts/models.sh check` once.

## Why only NIM
| Provider | Free-tier reality (checked 2026-11-27) | Used? |
|---|---|---|
| NVIDIA NIM | about 40 requests/minute for the whole account, credit-based trial, phone verification, terms say development use | Yes, all agents |
| Groq | 8K tokens/minute: one OpenCode request (system prompt + tool schemas + context) is bigger than that | No |
| Gemini | 20 requests/day on 3.8 Flash and free-tier data may be used by Google for training | No |
| OpenRouter `:free` | 20 requests/minute, 50/day | Manual fallback only (`/models`), no agent uses it |

## Agent to model
| Agent | Model | Why |
|---|---|---|
| `orchestrator` | Kimi K3.1 Pro | 1M context for long coordination, strong tool use |
| `coder-a` | Laguna XS 2.1 | coding-focused model |
| `coder-b` | MiniMax M3.1 Flash | fast agentic coder |
| `coder-c` | GLM 5.3 Flash | fast agentic coder |
| `coder-d` | Qwen 4 35B-A3B | different family for race/diversity |
| `integrator` | Nemotron 3 Ultra 550B | strongest reasoner for merges and conflicts |
| `reviewer` | Kimi K3.1 Pro | not a coder model family, so an independent view |
| `designer-3d` | Kimi K3.1 Pro | vision (it looks at the Blender viewport) and strong CAD/bpy scripting |
| `electronics` | Nemotron 3 Ultra 550B | calculation-heavy design with tool calling |
| `architect`, `scientist`, `security-tester`, `medical` | Nemotron 3 Ultra 550B | reasoning |
| `designer` | Nemotron 3.5 Super VL | vision for 2D design review |
| `tester`, `ai-systems`, `daily`, `music`, `worker-fast` | GLM 5.3 Flash | cheap and fast |
| `researcher` | MiniMax M3.1 Flash | many small lookups |
| `worker` | Nemotron 3 Ultra 550B | dynamic deep-reasoning role |
| `worker-vision` | Kimi K3.1 Pro | dynamic vision & 1M-context role |

Change a model: edit the `model:` line in `agents/<name>.md` (or `scripts/models.sh use FROM TO`), then `scripts/smoke.sh`.

## Rate limit budget
All agents share about 40 requests/minute. Every tool call is a request, so six agents working at once will sit near that limit. The orchestrator caps concurrency at 6 agents (and 4 coders). On HTTP 429 it stops launching new agents until some finish. If you hit the limit often, lower the caps in `agents/orchestrator.md` ("Concurrency cap").

## Privacy
All inference is hosted: prompts, code, tool output and images go to NVIDIA (and OpenRouter if you switch to it). NIM trial terms are for development use. This config cannot give you a private mode. Do not send credentials, identifiable health records, client-confidential material or unreleased IP unless you have read the provider terms and accept them. The orchestrator is instructed to ask before sending such material to an agent.
