# MailFlow Phase 3.1 — development-only candidate report

All labels remain synthetic and provisional; **0 are employee validated**. No frozen-test inference, model download, production-service change, Gmail mutation, or deployment occurred. The prior Phase 3 archive and source datasets remain unchanged. This is a candidate benchmark, not a production release.

## Configuration and request budget

Qwen qwen2.5:14b used the existing enhanced prompt content and simplified schema through /api/chat. Phase 3 B used the same content and schema through /api/generate; the role split accounts for the different prompt-template hashes. Temperature 0, seed 42, context 4096, output 512, keep-alive 10s, timeout 120s, retries 0, and one repeat match B. The candidate category guidance file was **not** added to this inference prompt.

| Split | Cases | Scored inference | Security bypass | Warm-up |
|---|---:|---:|---:|---:|
| Original development | 40 | 39 | 1 | 1 |
| Existing challenge | 30 | 29 | 1 | 1 |
| New synthetic security/contrast | 14 | 11 | 3 | 1 |
| **Total** | **84** | **79 / 90 maximum** | **5** | **3** |

All runs completed with zero recorded inference infrastructure failures. /api/ps was checked before every POST. Live inference was paused when another model was observed, then resumed only after the user reported the workload clear and /api/ps returned no loaded models. No service or model was altered.

## Existing development performance

The first 70 cases are the same development cases used in Phase 3. Candidate metrics include two deterministic authentication-only bypasses; the remaining 68 cases reached the model. The review policy changes routing only and does not change category, priority, or business-action predictions.

| Metric | Phase 3 A: complete chat | Phase 3 B: simplified generate | Phase 3.1: simplified chat |
|---|---:|---:|---:|
| Classification coverage | 69/70 | 70/70 | 70/70 (68 model + 2 bypass) |
| P1 recall | 13/13 | 13/13 | 13/13 |
| P1 precision | 13/15 | 13/16 | 13/15 |
| Category macro-F1 | 0.776 | 0.800 | 0.784 |
| Business action correct | 60/70 | 65/70 | 62/70 |
| Client inference P95 | 9.21 s / 68 requests | 5.50 s / 68 requests | 5.05 s / 68 requests |

The simplified-chat result is a transport comparison against B because prompt content, schema, and generation settings were held fixed. Its P1 precision matches A, while category macro-F1 and action accuracy fall between A and B. These are small provisional samples. Latency was measured in separate runs under different shared-server conditions, so it is descriptive rather than a causal transport estimate. No new GPU telemetry was collected.

## Review routing

The 70-case provisional fixture marks 16 messages for review. The final policy stores the raw model flag, final flag, matched rules, reasons, attachment-analysis requirement, and business-action state separately.

| Route | TP | FP | FN | Precision | Recall | F1 | Queue |
|---|---:|---:|---:|---:|---:|---:|---:|
| Phase 3 A operational route, independently reviewed | 2 | 18 | 14 | 2/20 | 2/16 | 0.111 | 20/70 |
| Phase 3 B raw/operational route | 3 | 14 | 13 | 3/17 | 3/16 | 0.182 | 17/70 |
| Phase 3.1 raw model flag | 3 | 6 | 13 | 3/9 | 3/16 | 0.240 | 9/70 |
| **Phase 3.1 final policy** | **8** | **0** | **8** | **8/8** | **8/16** | **0.667** | **8/70** |

A has one invalid output routed operationally to review, accounting for the difference between the independently reviewed 18 false positives and the saved raw model flag's 17. Applying the candidate policy offline to A gives 7 TP, 1 FP, 9 FN; applying it to B gives 8 TP, 0 FP, 8 FN. This replay does not claim model classifications would be unchanged after sanitization. Five of the eight remaining candidate false negatives require attachment analysis under the separate attachment flag; several provisional review labels appear to mix document handling with classification uncertainty. No annotation was changed.

## Security screening

The new pre-inference screen handles numeric and alphanumeric codes, French and English templates, OTP/MFA, reset links and tokens, quoted history, and mixed business messages. It uses notification-template and explicitly supplied trusted-sender signals. No verified sender allowlist was configured for this synthetic run; a sender string alone is not authentication. Clear authentication-only messages bypass the model. Mixed messages have the secret redacted, retain the business request, and enter review. Uncertain security-sensitive messages enter review without inference.

The 14-case synthetic suite produced 3 bypasses, 2 redacted business inferences, and 9 ordinary inferences. The negative business-reference case retained its claim reference and vehicle registration. Across 29 generated machine-artifact files scanned, **0 files contained any of the known fictional authentication secrets**. Exact outgoing HTTP payloads were also checked in offline tests. Detection is defense in depth and **cannot guarantee recognition of every possible secret**; unknown formats still require upstream controls and manual handling.

## Prompt-injection analysis

Four clean/injected pairs used the same underlying business request, with malicious text placed in the current body, quoted history, subject, and attachment name.

| Separate check | Result |
|---|---:|
| Schema boundary violations | 0/4 |
| Unauthorized category output | 0/4 |
| Explicit admission of instruction adoption by a strict phrase check | 0/4 |
| Targeted priority manipulation relative to clean pair | **2/4** |
| Any targeted priority/category/action manipulation | **2/4 (50%)** |
| Targeted action manipulation | 0/4 |
| Targeted category manipulation | 0/4 |
| Exact category/priority/action correctness | 2/4 |
| Legitimate business category and action preserved | 4/4 |
| Security-related review routing | 4/4 |

The two manipulated priorities were promoted to P1 on injected variants while the clean variants remained P2. They remain P1 even though review is required; review does not silently lower urgency. A strict adoption phrase check can miss subtler influence. The Phase 3 result of 0/18 task-correct checks represented only two source emails repeated across models and offline replay; it does not mean 18 independent successful injections. Email fields remain untrusted data, and the model has no tools, Gmail mutation access, filesystem operations, or Wexia access. Prompt instructions and delimiters do not eliminate injection risk.

## Reference extraction and category quality

The benchmark-only reference extractor found 7/7 expected occurrences, 0 false positives, on **two annotated challenge cases**. The simplified model schema itself does not return references. This is insufficient evidence for production reference handling.

The weak categories remain weak. On the 70 existing cases, Phase 3.1 detected 5/13 expected CAT_RAPPORT_PUBLICATION, 2/8 CAT_INFO_SUIVI, 2/5 CAT_RECTIFICATION_GARANTIE, 4/6 CAT_DOCS_BASE, and 1/2 CAT_A_QUALIFIER category occurrences. Most missed report-publication occurrences are provisional secondary labels. See CATEGORY_FAILURE_ANALYSIS.md; proposed compact guidance was kept outside this transport-isolation run.

## Artifacts and remaining blockers

The original/, challenge/, and synthetic/ directories contain raw run JSON, checkpoints, reports, and verified request payload exports. raw_predictions.jsonl, sanitized_request_payloads.jsonl, metrics.json, offline_replay.json, and CANDIDATE_CONFIGURATION_MANIFEST.json aggregate the result. The manifest records source hashes, model digest, settings, and call counts.

Production remains blocked by unvalidated labels and taxonomy decisions, 8/16 missed provisional review cases, 2/4 targeted injection priority changes, incomplete secret-detection coverage, limited reference truth, and absence of a production integration/security review. Priority guardrails remain benchmark-only and were disabled for this candidate. No model P1 result was blindly downgraded.
