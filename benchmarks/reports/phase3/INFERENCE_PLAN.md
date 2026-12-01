# Phase 3 development inference plan

Prepared before live inference. All annotations are synthetic and provisional. The frozen test split is excluded.

## Inputs and conditions

- Original development split: 40 cases; challenge development suite: 30 cases. Each contains one confidently recognized synthetic OTP placeholder that bypasses inference in A and B.
- Models: `qwen2.5:7b`, `qwen2.5:14b`, `mistral-nemo:latest`. Verify installed digests through `/api/tags`; no model download.
- A: `enhanced_prompt`, `/api/chat`, complete original output schema.
- B: `simplified_schema`, `/api/generate`, reduced output schema.
- C: `hybrid`, offline replay of B's raw responses, deterministic candidate extraction and guardrails. Across all 70 development cases, B and C have identical prompt text, schema and generation options. The prompt template hash is `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697` for both. No C inference request is planned.

## Request budget

| Condition | Split | Scheduled classifications | OTP bypasses | Scored inference calls | Warm-ups |
|---|---|---:|---:|---:|---:|
| A | Original development | 120 | 3 | 117 | 3 |
| A | Challenge development | 90 | 3 | 87 | 3 |
| B | Original development | 120 | 3 | 117 | 3 |
| B | Challenge development | 90 | 3 | 87 | 3 |
| C | Both, offline replay | 210 | Reused | 0 | 0 |

Total new Ollama generation calls planned: **408 scored + 12 warm-ups = 420**, sequential. `/api/tags` and `/api/ps` are read-only metadata calls outside this generation count. Stop on an infrastructure failure or observed production contention. Checkpoint after every case.

## Settings

Temperature `0`, seed `42`, `num_ctx=4096`, `num_predict=512`, `keep_alive=10s`, timeout `120s`, retries `0`, repeats `1`. These match Phase 2 generation settings. Model residency and production load may differ between runs, so elapsed-time comparisons remain observational. GPU telemetry is collected separately and will not be estimated here.
