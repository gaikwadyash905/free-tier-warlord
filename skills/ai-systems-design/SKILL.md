---
name: ai-systems-design
description: "Use when designing AI/ML systems: model selection, training pipelines, RAG, agents, fine-tuning, inference serving, evaluation, and MLOps. Covers both research and production."
---

## Requirements capture

Before any design:
- Task type: generation / classification / retrieval / reasoning / multimodal
- Latency SLA: TTFT (time to first token) and TBT (time between tokens) in ms
- Throughput: requests/second sustained
- VRAM budget: GB available (single GPU, multi-GPU, CPU offload allowed?)
- Privacy: can data leave the machine? can a hosted API see prompts?
- Licence: MIT / Apache 2 / Llama community / commercial? end-use restrictions?
- Cost ceiling: $/1M tokens or $/month

## Model selection arithmetic

VRAM estimate (inference):
```
VRAM_GB = (params × dtype_bytes) × 1.2   # 20% overhead for KV cache + activations
         = e.g. 7B × 2 (fp16) × 1.2 = 16.8 GB
```

For long contexts add: `kv_cache_GB = 2 × layers × heads × head_dim × seq_len × dtype_bytes / 1e9`

## Model selection table template

| Model | Params | Context | VRAM @fp16 | VRAM @q4 | SWE-Bench | Licence | Cost/MTok in | Cost/MTok out |
|---|---|---|---|---|---|---|---|---|
| Llama 3.3 70B Instruct (NVIDIA NIM) | 70B | 131K | hosted | hosted | — | Meta Llama 3.3 Community License + NVIDIA trial terms | free trial endpoint; no daily cap documented | same |
| Step 5 Preview (NVIDIA NIM) | 600B MoE / 27B active | up to 1M | hosted | hosted | — | StepFun Model License 1.0 + NVIDIA trial terms | free trial endpoint; limits not published as a guaranteed quota | same |

Always cite: source, date, evaluation methodology, the exact provider/API deployment, and whether pricing/limits are confirmed or inferred. Do not equate a free trial endpoint with an unlimited free tier.

## RAG design checklist

- [ ] Chunking strategy chosen: fixed-size / sentence / semantic / hierarchical
- [ ] Chunk size + overlap tuned to retrieval granularity
- [ ] Embedding model selected: dimension, licence, speed, quality
- [ ] Vector DB chosen: Chroma (local) / Qdrant / pgvector / Weaviate
- [ ] Retrieval mode: dense / BM25 / hybrid / re-ranking pipeline
- [ ] Re-ranker model (if used): cross-encoder vs. bi-encoder trade-off
- [ ] Citation / attribution: sources surfaced in response?
- [ ] Eval: retrieval@k, MRR, context precision/recall (RAGAS or custom)

## Fine-tuning decision tree

```
Task fits base model prompting?       → prompt engineering only
Not enough → few-shot / RAG?          → RAG
Not enough → fine-tuning:
  VRAM > 40 GB?                       → LoRA (rank 16–64, alpha = 2×rank)
  VRAM 8–24 GB?                       → QLoRA (4-bit base + LoRA)
  Dataset < 1K examples?              → SFT only; risk of overfitting
  Alignment needed?                   → DPO (simpler) or GRPO (RL)
  Instruction following only?         → SFT on (prompt, response) pairs
```

## Inference serving checklist

- [ ] Serving stack: vLLM / TGI / llama.cpp / Ollama — chosen for latency/throughput/VRAM trade-off
- [ ] Batching: continuous batching enabled
- [ ] KV cache: quantised (fp8 KV) if memory-constrained
- [ ] Speculative decoding: drafter model chosen (3–5× speedup for TTFT-sensitive paths)
- [ ] API: OpenAI-compatible endpoint (easy client integration)
- [ ] Auth and rate limiting in front of serving endpoint
- [ ] Monitoring: request latency (p50/p95/p99), TTFT, TBT, error rate, GPU utilisation

## Evaluation plan template

| Metric | Dataset | Baseline | Target | Tool |
|---|---|---|---|---|
| Task accuracy | custom held-out | GPT-3.5 score | +10% | custom eval script |
| Hallucination rate | TruthfulQA subset | — | < 5% | LLM-as-judge |
| Latency (TTFT p95) | synthetic load | — | < 500 ms | locust |
| Safety (refusal rate) | custom red-team set | — | > 99% | eval script |

## Production checklist

- [ ] Serving stack deployed and load-tested
- [ ] Auth: API keys or JWT, rate limiting per key
- [ ] Logging: request/response logged (redacted if needed), latency, model version
- [ ] Alerting: p95 latency spike, error rate > 1%, GPU memory > 90%
- [ ] Model versioning: rollback plan if new model regresses
- [ ] Fallback: secondary model or degraded mode if primary is down
- [ ] Cost monitoring: token count logged, budget alert set
