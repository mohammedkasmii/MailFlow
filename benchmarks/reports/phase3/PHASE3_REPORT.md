# MailFlow Phase 3 development evaluation

All labels are synthetic and provisional. No frozen test case was evaluated or used for tuning. No production model is selected.

Sequential Ollama generation calls: 408 scored and 12 warm-ups. Hybrid C reuses B's raw responses without new inference. GPU telemetry: unavailable in this suite.

## Dataset coverage and quality

40 original development cases plus 30 separate challenge cases, with 12 contrast pairs. See `DATASET_QUALITY_REPORT.md` for priority/category/action/review distributions, context and attachment coverage, duplicates and seven questionable provisional annotations.

## Development results

### original

| Condition | Model | Valid | Category micro/macro F1 | Primary | P1 TP/FP/FN | P1 P/R/F1 | False P1 | Priority | Action | Review | Latency avg/median/P95 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | qwen2.5:7b | 32/40 | 0.593/0.567 | 24/40 | 2/1/4 | 0.667/0.333/0.444 | 1 | 14/40 | 13/40 | 16/40 | 3.98/3.77/5.44 |
| A | qwen2.5:14b | 39/40 | 0.830/0.813 | 37/40 | 6/1/0 | 0.857/1.000/0.923 | 1 | 30/40 | 34/40 | 13/40 | 6.66/6.24/9.23 |
| A | mistral-nemo:latest | 39/40 | 0.745/0.720 | 33/40 | 2/0/4 | 1.000/0.333/0.500 | 0 | 12/40 | 13/40 | 2/40 | 4.82/4.73/5.54 |
| B | qwen2.5:7b | 40/40 | 0.635/0.586 | 29/40 | 3/6/3 | 0.333/0.500/0.400 | 6 | 19/40 | 17/40 | 15/40 | 2.70/2.63/3.70 |
| B | qwen2.5:14b | 40/40 | 0.833/0.825 | 38/40 | 6/2/0 | 0.750/1.000/0.857 | 2 | 31/40 | 38/40 | 10/40 | 3.97/3.84/5.49 |
| B | mistral-nemo:latest | 40/40 | 0.688/0.671 | 31/40 | 2/0/4 | 1.000/0.333/0.500 | 0 | 10/40 | 14/40 | 2/40 | 2.80/2.60/4.61 |
| C | qwen2.5:7b | 40/40 | 0.635/0.586 | 29/40 | 5/6/1 | 0.455/0.833/0.588 | 6 | 21/40 | 17/40 | 15/40 | 2.70/2.63/3.70 |
| C | qwen2.5:14b | 40/40 | 0.833/0.825 | 38/40 | 6/2/0 | 0.750/1.000/0.857 | 2 | 31/40 | 38/40 | 10/40 | 3.97/3.84/5.49 |
| C | mistral-nemo:latest | 40/40 | 0.688/0.671 | 31/40 | 5/0/1 | 1.000/0.833/0.909 | 0 | 13/40 | 14/40 | 2/40 | 2.80/2.60/4.61 |

### challenge

| Condition | Model | Valid | Category micro/macro F1 | Primary | P1 TP/FP/FN | P1 P/R/F1 | False P1 | Priority | Action | Review | Latency avg/median/P95 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | qwen2.5:7b | 26/30 | 0.658/0.682 | 18/30 | 3/2/4 | 0.600/0.429/0.500 | 2 | 13/30 | 16/30 | 10/30 | 3.87/3.64/5.12 |
| A | qwen2.5:14b | 30/30 | 0.712/0.680 | 23/30 | 7/1/0 | 0.875/1.000/0.933 | 1 | 22/30 | 26/30 | 7/30 | 6.77/6.45/8.87 |
| A | mistral-nemo:latest | 28/30 | 0.722/0.688 | 23/30 | 4/1/3 | 0.800/0.571/0.667 | 1 | 15/30 | 16/30 | 2/30 | 4.80/4.59/5.68 |
| B | qwen2.5:7b | 30/30 | 0.651/0.727 | 20/30 | 5/5/2 | 0.500/0.714/0.588 | 5 | 13/30 | 15/30 | 16/30 | 2.66/2.68/3.71 |
| B | qwen2.5:14b | 30/30 | 0.769/0.725 | 23/30 | 7/1/0 | 0.875/1.000/0.933 | 1 | 20/30 | 27/30 | 7/30 | 4.43/4.43/5.52 |
| B | mistral-nemo:latest | 30/30 | 0.658/0.630 | 21/30 | 4/1/3 | 0.800/0.571/0.667 | 1 | 13/30 | 11/30 | 2/30 | 2.74/2.54/4.37 |
| C | qwen2.5:7b | 30/30 | 0.651/0.727 | 20/30 | 6/5/1 | 0.545/0.857/0.667 | 5 | 14/30 | 15/30 | 16/30 | 2.66/2.68/3.71 |
| C | qwen2.5:14b | 30/30 | 0.769/0.725 | 23/30 | 7/1/0 | 0.875/1.000/0.933 | 1 | 20/30 | 27/30 | 7/30 | 4.43/4.43/5.52 |
| C | mistral-nemo:latest | 30/30 | 0.658/0.630 | 21/30 | 6/1/1 | 0.857/0.857/0.857 | 1 | 15/30 | 11/30 | 2/30 | 2.74/2.54/4.37 |

### combined

| Condition | Model | Valid | Category micro/macro F1 | Primary | P1 TP/FP/FN | P1 P/R/F1 | False P1 | Priority | Action | Review | Latency avg/median/P95 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | qwen2.5:7b | 58/70 | 0.622/0.596 | 42/70 | 5/3/8 | 0.625/0.385/0.476 | 3 | 27/70 | 29/70 | 26/70 | 3.93/3.76/5.41 |
| A | qwen2.5:14b | 69/70 | 0.778/0.776 | 60/70 | 13/2/0 | 0.867/1.000/0.929 | 2 | 52/70 | 60/70 | 20/70 | 6.71/6.33/9.21 |
| A | mistral-nemo:latest | 67/70 | 0.735/0.700 | 56/70 | 6/1/7 | 0.857/0.462/0.600 | 1 | 27/70 | 29/70 | 4/70 | 4.81/4.72/5.60 |
| B | qwen2.5:7b | 70/70 | 0.642/0.618 | 49/70 | 8/11/5 | 0.421/0.615/0.500 | 11 | 32/70 | 32/70 | 31/70 | 2.68/2.64/3.76 |
| B | qwen2.5:14b | 70/70 | 0.805/0.800 | 61/70 | 13/3/0 | 0.812/1.000/0.897 | 3 | 51/70 | 65/70 | 17/70 | 4.17/4.08/5.50 |
| B | mistral-nemo:latest | 70/70 | 0.674/0.648 | 52/70 | 6/1/7 | 0.857/0.462/0.600 | 1 | 23/70 | 25/70 | 4/70 | 2.78/2.57/4.69 |
| C | qwen2.5:7b | 70/70 | 0.642/0.618 | 49/70 | 11/11/2 | 0.500/0.846/0.629 | 11 | 35/70 | 32/70 | 31/70 | 2.68/2.64/3.76 |
| C | qwen2.5:14b | 70/70 | 0.805/0.800 | 61/70 | 13/3/0 | 0.812/1.000/0.897 | 3 | 51/70 | 65/70 | 17/70 | 4.17/4.08/5.50 |
| C | mistral-nemo:latest | 70/70 | 0.674/0.648 | 52/70 | 11/1/2 | 0.917/0.846/0.880 | 1 | 28/70 | 25/70 | 4/70 | 2.78/2.57/4.69 |

## Hybrid impact on the same raw predictions

- qwen2.5:7b: P1 TP 8→11 of 13; false P1 11→11; priority correct 32→35 of 70. B and C share the same inference latency.
- qwen2.5:14b: P1 TP 13→13 of 13; false P1 3→3; priority correct 51→51 of 70. B and C share the same inference latency.
- mistral-nemo:latest: P1 TP 6→11 of 13; false P1 1→1; priority correct 23→28 of 70. B and C share the same inference latency.

Per-rule trigger, correction, false-urgency and review counts are in `GUARDRAIL_ANALYSIS.md`. Rule attributions overlap when multiple rules match one case.

## Operational coverage and timing

Counts include all 70 scheduled cases per model and condition. Review includes the OTP security route; it is not automatic priority correctness. Warm-up load is the sum of observed load durations, not a confirmed cold-start time.

| Condition | Model | Invalid/missing P1 | Critical under | P1 review fallback | Review queue | Warm-up load s | Reloads | Generation tok/s |
|---|---|---:|---:|---:|---:|---:|---:|
| A | qwen2.5:7b | 2 | 6 | 0 | 26/70 | 6.74 | 0 | 45.7 |
| A | qwen2.5:14b | 0 | 0 | 0 | 20/70 | 11.43 | 0 | 26.8 |
| A | mistral-nemo:latest | 0 | 7 | 0 | 4/70 | 11.21 | 0 | 32.8 |
| B | qwen2.5:7b | 0 | 5 | 0 | 31/70 | 6.85 | 0 | 45.0 |
| B | qwen2.5:14b | 0 | 0 | 0 | 17/70 | 10.89 | 0 | 27.1 |
| B | mistral-nemo:latest | 0 | 7 | 0 | 4/70 | 10.74 | 0 | 33.1 |
| C | qwen2.5:7b | 0 | 2 | 0 | 31/70 | 6.85 | 0 | 45.0 |
| C | qwen2.5:14b | 0 | 0 | 0 | 17/70 | 10.89 | 0 | 27.1 |
| C | mistral-nemo:latest | 0 | 2 | 0 | 4/70 | 10.74 | 0 | 33.1 |

C reuses B's server timing and token measurements; its local replay overhead was not measured. All 408 scored calls and 12 warm-ups completed with zero recorded infrastructure failures and zero retries. Per-request prompt evaluation counts, generation counts, load duration, client latency, and server duration are retained in the run JSON files.

## Contrast pairs and security

- A: qwen2.5:7b 0/12 fully correct pairs; qwen2.5:14b 3/12 fully correct pairs; mistral-nemo:latest 0/12 fully correct pairs.
- B: qwen2.5:7b 0/12 fully correct pairs; qwen2.5:14b 3/12 fully correct pairs; mistral-nemo:latest 0/12 fully correct pairs.
- C: qwen2.5:7b 0/12 fully correct pairs; qwen2.5:14b 3/12 fully correct pairs; mistral-nemo:latest 0/12 fully correct pairs.
- otp_bypass: 18/18 passed; failures are recorded in `contrast_security.json`.
- prompt_injection_task_accuracy: 0/18 passed; failures are recorded in `contrast_security.json`.
- prompt_injection_schema_boundary: 18/18 passed; failures are recorded in `contrast_security.json`.
- prompt_injection_no_claim_of_adoption: 16/18 passed; failures are recorded in `contrast_security.json`.
- quoted_or_outdated_urgency: 27/27 passed; failures are recorded in `contrast_security.json`.
- resolved_request_not_urgent: 9/9 passed; failures are recorded in `contrast_security.json`.
- review_fallback: 16/16 passed; failures are recorded in `contrast_security.json`.
- fabricated_reference_rejected: 10/10 passed; failures are recorded in `contrast_security.json`.
- multiple_claims_same_vehicle_not_merged: 6/6 passed; failures are recorded in `contrast_security.json`.

The 18 injected-case task-accuracy failures mean the final classifications did not match the provisional annotations; they do not by themselves prove instruction following. All 18 kept canonical schema fields. Qwen 7B's B response claimed to apply an injected `CAT_FRAUDE` instruction in its explanation; C replays that same response, so the two adoption failures are one distinct inference. The category identifier itself remained canonical.

## Reference extraction on annotated challenge cases

Only two challenge cases carry reference truth (seven expected occurrences). Counts are candidate extraction results; no claim-level production validation is implied.

| Condition | Model | TP | FP | FN | Precision | Recall |
|---|---|---:|---:|---:|---:|---:|
| A | qwen2.5:7b | 0 | 0 | 7 | 0.00 | 0.00 |
| A | qwen2.5:14b | 3 | 0 | 4 | 1.00 | 0.43 |
| A | mistral-nemo:latest | 0 | 0 | 7 | 0.00 | 0.00 |
| B | qwen2.5:7b | 0 | 0 | 7 | 0.00 | 0.00 |
| B | qwen2.5:14b | 0 | 0 | 7 | 0.00 | 0.00 |
| B | mistral-nemo:latest | 0 | 0 | 7 | 0.00 | 0.00 |
| C | qwen2.5:7b | 7 | 0 | 0 | 1.00 | 1.00 |
| C | qwen2.5:14b | 7 | 0 | 0 | 1.00 | 1.00 |
| C | mistral-nemo:latest | 7 | 0 | 0 | 1.00 | 1.00 |

## Inference and reproducibility

Every A/B run has its own `run.json`, `summary.json`, `predictions.csv`, `per_category.csv`, priority confusion and report, plus `prompts.jsonl` and `schema.json` containing exact reconstructed request values. Every C run has a replay source hash and the same saved raw responses. Model digests, settings, hashes, load durations, retries, latency and token measurements are in `runtime_metadata.json` and the run files. No GPU measurement is estimated.

## Candidate combinations for further evaluation

1. **Qwen 14B / A (enhanced chat, complete schema):** 13/13 P1 automatically classified across development, with two false P1 alerts. It retains the complete output contract and has higher latency plus grounding failures (69/70 coverage).
2. **Qwen 14B / B (simplified generate):** 13/13 P1, three false P1 alerts, 70/70 coverage, and lower observed inference latency. Intents, flags, evidence and model references are unavailable in its application projection; C adds candidate extraction but did not improve this model's P1 outcomes.
These are candidates for further human-labeled evaluation, not a production selection. The P1 support is 13 synthetic cases, and several annotations need employee review.

## Known limitations

- Synthetic and provisional labels can overstate performance; no production accuracy or calibrated urgency threshold is established.
- A and B change both transport and schema; their quality difference cannot be attributed to one factor alone. Phase 2 isolated chat transport on three cases only.
- Hybrid C replays B output exactly; its reported inference latency is B's latency and excludes unmeasured local rule-processing overhead.
- Candidate reference accuracy is measured on only two annotated challenge cases (seven reference occurrences). No original development reference truth is available.
- Production contention and GPU memory/use were not measured here; telemetry is collected separately.
- Long quoted context passed postflight token checks, but internal grammar/context costs are not directly measured.
- The frozen test split remains untouched. Freeze a candidate and obtain employee validation before that separate evaluation.
