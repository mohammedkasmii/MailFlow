# Phase 4.3 final corrections and Phase 4.5 benchmark preparation — completion report

**Date:** 1 December 2026 · **Status:** submitted for independent Codex review; not self-approved.

**What was not done:**
- No live inference, paid API call, billing activation, Gmail or Studio access, production access or GPU use.
- No frozen-dataset or historical-artifact change.
- No Git operation.
- Phase 4.2 was not reopened. The only boundary change is a new entry point and dataset kind with **no** registered scope (§2.3).

## Part A — Phase 4.3 final corrections

The Codex closure review was read from the local Codex session transcript.

| Codex finding | Correction | Regression check |
|---|---|---|
| EX-17: unknown action from missing context, but no review | EX-17 now has `requires_review: true` with `MISSING_CONTEXT`. New skill rule and shared contract rule: `business_action_required = null` requires `MISSING_CONTEXT` or `AMBIGUOUS_REQUEST`, except a plain document transmission (`TRANSMIT_DOCUMENT` only, e.g. EX-06) | `test_phase43_final.py`: EX-17 passes, EX-17 without review fails, EX-06 stays valid |
| Guide Q3 conflicts with the plan | Q3 now asks whether the Ask Gemini with skills step keeps **approved Drive knowledge** while **raw mailbox content** is unavailable, and notes that "Web only" does not satisfy it. The checklist is reordered into the three decisive checks | Q3 wording test against the plan |
| Stale example count in the plan | 15 → 17 | Count derived from `examples.json` |
| Custom-starter authentication too narrow | Three documented routes: HTTP add-on user refresh token, Apps Script managed OAuth, service account (mentioned, not detailed) | Guide row test |
| Studio vs Workspace AI limits conflated | Studio run cap "resets every 24 hours" (number unpublished); Workspace AI usage limits reset at 12 AM PT; not established as the same counter | Guide row test |
| "Web only" and the skills step | Documented: "Web only" blocks Workspace data but also Drive knowledge. The exact Ask Gemini with skills behaviour is unresolved in the tenant | Guide text test |

**Result:** the package regenerates (17 examples, about 39,400 estimated upload tokens) and validates **58/58**.

## Part B — Phase 4.5 preparation

| Deliverable | Location |
|---|---|
| Current Gemini model and pricing research (sources, dates, uncertainties) | [GEMINI_MODEL_RESEARCH_20261201.md](GEMINI_MODEL_RESEARCH_20261201.md) |
| Benchmark plan (configurations A–E, variants, methodology, comparability limits) | [PHASE_4_5_BENCHMARK_PLAN.md](PHASE_4_5_BENCHMARK_PLAN.md) |
| Reproducible prompt variants with manifest | `benchmarks/prompts/phase4_5/` (built by `tools/build_prompt_variants.py`; authored rules in `benchmarks/prompts/authoring/`) |
| Offline tooling | `benchmarks/src/mailflow_benchmark/gemini/` (adapter, config, pricing, harness, metrics) and `benchmarks/src/mailflow_benchmark/output_contract.py` |
| Mocked tests | `benchmarks/tests/test_phase45_gemini_tooling.py` (22) |
| Cost simulation | `benchmarks/tools/simulate_gemini_costs.py` → `benchmarks/reports/phase4_5_prep/COST_SIMULATION.{md,json}` |
| Proposed first live experiment | Plan §7 and `benchmarks/prompts/phase4_5/experiments/first_live_experiment.json` |

### 2.1 Research highlights (2026-12-01)

**Candidates.**

| Model | Status | Price per 1M tokens |
|---|---|---|
| `gemini-3.5-flash-lite` | Stable, no shutdown announced | $0.30 input / $2.50 output |
| `gemini-3.8-flash` | Stable | $0.75 / $3.75, **doubling to $1.50 / $7.50 on 1 January 2027** |

**Ruled out.**
- `gemini-3.1-flash-lite` is cheaper but shuts down on 7 May 2027.
- `gemini-2.5-flash` and `gemini-2.5-pro` shut down on 1 December 2026.

**Technical facts that shaped the adapter.**
- Structured output takes a JSON schema through `response_format`.
- Thinking is set with `thinking_level` and billed as output.
- The Interactions API stores interactions by default (55 days on the paid tier), so the adapter sends `store: false`.
- Explicit caching exists only on GenerateContent.

**Data handling.** On the paid Developer API, data is not used to improve Google's products. Vertex AI documents zero-data-retention controls.

**Open items.**
- Morocco is an available region, but Vertex AI pricing and per-region availability were not retrieved.
- Tier-1 rate limits per model are not published.
- The current MAD rate was not found (latest: 9.855 on 2 October 2026).

### 2.2 Variants and the 39k-token question

The complete Studio package is about 32,100 estimated system tokens; with the schema, about 36,600 per request.

| Variant | Fixed input per request (estimated tokens) |
|---|---|
| Compact | ~9,980 (system prompt ~5,490) |
| Minimal | ~5,000 |
| Complete | ~36,600 |

**Section analysis.**
- Needed per inference: the method and the security rules.
- Partly needed: the taxonomy core, the facts and a few examples.
- Rarely needed: the candidate rules and edge cases.
- Not needed per inference: sender families.

The JSON schema (~4,500 tokens, 83-value enum) is the largest fixed cost after the prompt. Variant D tests whether the compact choice loses accuracy.

### 2.3 Tooling design notes

- **Screening.** The harness reuses the verified screening primitives (screen → outbound scan → second screen); held cases make **no** request.
- **Synthetic-only boundary.**
  - The harness has its own entry point `gemini_harness`, with a new dataset kind `facts`.
  - **No scope is registered**, so it refuses every dataset until a human-reviewed registration exists. A test proves this. `REVIEWED_SCOPES` is unchanged.
- **Shared output contract.** The rules (grounded evidence, cross-field, identifiers) are one implementation, used by both the package validator and the harness.
- **Offline by default.** The adapter cannot reach the network without a mock transport or explicit `allow_live=True`. The API key is read from the environment only. Retries are bounded and statuses are content-free.

### 2.4 Cost simulation (estimates)

Compact prompt, 100 e-mails/day, prices from January 2027:

| Mode | Monthly cost |
|---|---|
| Flash-Lite | ≈ $15 (152 MAD) |
| Flash-Lite + 15% escalation | ≈ $26 (260 MAD) |
| Flash only | ≈ $73 (721 MAD) |

A plausible 70% implicit-cache hit reduces each figure by about 40%. Every assumption is listed in the plan and in the JSON output.

### 2.5 First live experiment (proposed, not authorised)

| Item | Proposal |
|---|---|
| Requests | 240 on 40 fictional Dev-2 cases: A and B twice each, M and D once each; C computed offline |
| Estimated cost | About $2.9 |
| Spend caps | $6 overall, per-configuration caps |
| Stop conditions | Explicit (plan §7) |
| Prerequisites | The Dev-2 dataset authored and registered, billing (Q-33), and written authorisation |

## Validation

| Check | Result |
|---|---|
| Offline suite, Windows default encoding | **257 passed** (228 previous + 7 Phase 4.3 final + 22 Phase 4.5 tooling) |
| Offline suite, UTF-8 mode | **257 passed** |
| Reproducibility under hash seeds 0 and 12345 | Package and variants REPRODUCIBLE |
| Historical prompt exports | 7/7 regenerate (pre-existing Phase 3 label drift unchanged) |
| KB validator | PASS, 1,386 checks (KB unchanged) |
| Docs consistency | PASS |
| Studio package | 58/58 PASS; `--check` REPRODUCIBLE |
| Prompt variants | `--check` REPRODUCIBLE; no confidential term; no P1–P4 outside fenced e-mail text |
| Historical artifacts / frozen datasets / `.git` | 161/161 match; unchanged; unchanged |

**Safety snapshot:** `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.5-prep-20261201T0034Z.tar.gz` (SHA-256 `1c97b1f1…5eb04f`, sidecar `OK`).

## Remaining limitations and decisions

1. Token figures are heuristic estimates; replace them with `countTokens` and measured usage before any budget decision.
2. Prices change. Flash doubles on 1 January 2027; re-verify on the day of any run.
3. Provider choice (Developer API vs Vertex AI) remains open; Vertex offers stronger retention controls.
4. The Dev-2 facts-labelled dataset still has to be authored and reviewed, and its registration needs owner and Codex review.
5. Explicit caching would require GenerateContent; the adapter currently uses Interactions.
6. Evidence matching is exact, with no typographic normalisation; it may undercount valid quotes from a real model.
7. Historical Qwen results are directional only.

## Reproduce (repository root, offline)

```bash
export PYTHONDONTWRITEBYTECODE=1
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
python -X utf8 tools/build_studio_package.py --check && python -X utf8 tools/validate_studio_package.py
python -X utf8 tools/build_prompt_variants.py --check
python -X utf8 benchmarks/tools/simulate_gemini_costs.py          # prints the estimate tables
python -X utf8 tools/validate_knowledge_base.py && python -X utf8 tools/check_docs_consistency.py
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
```
