# Phase 3.1 review policy analysis

The policy in review_policy.py is independent of the model's requires_review field. Each decision records the raw model flag, final flag, matched rules, reasons, review kinds, attachment-analysis requirement, and business-action requirement. It does not infer urgency from a review flag and does not change model priority.

## Rules

The candidate considers invalid/missing or unsupported classifications, an unqualified fallback category, ambiguous attachment-only content, missing context, multiple or conflicting claim references, suspected prompt injection, unsupported priority claims in email content, mixed authentication/business content, and conflicts between current content and historical context. A model review flag is retained but only contributes when its explanation expresses classification uncertainty. An ordinary action request or a named attachment alone does not force classification review. Attachment-analysis need is recorded separately.

## Existing 70-case replay

The provisional fixture marks 16 cases for review. Counts below include all 70 scheduled cases.

| Condition | TP | FP | FN | Precision | Recall | F1 | Queue |
|---|---:|---:|---:|---:|---:|---:|---:|
| Phase 3 A operational review | 2 | 18 | 14 | 2/20 | 2/16 | 0.111 | 20/70 |
| Phase 3 B raw review | 3 | 14 | 13 | 3/17 | 3/16 | 0.182 | 17/70 |
| Candidate policy replayed on A | 7 | 1 | 9 | 7/8 | 7/16 | 0.583 | 8/70 |
| Candidate policy replayed on B | 8 | 0 | 8 | 8/8 | 8/16 | 0.667 | 8/70 |
| Phase 3.1 raw model flag | 3 | 6 | 13 | 3/9 | 3/16 | 0.240 | 9/70 |
| **Phase 3.1 final policy** | **8** | **0** | **8** | **8/8** | **8/16** | **0.667** | **8/70** |

The A raw model field alone had 17 false positives; an invalid output was also routed operationally to review, yielding the independently reviewed 18. The candidate replay applies policy rules to saved classifications, so it cannot estimate how sanitization would change the model's answer. The new live candidate confirms the same 8/0/8 final routing counts on its own predictions.

The final candidate's eight missed provisional cases are DEV-002, DEV-018, DEV-019, DEV-025, CHAL-014, CHAL-020, CHAL-022, and CHAL-029. Five carry an attachment-analysis flag even though classification is sufficiently supported. The two secondary-delivery failures have conflicting review-label interpretations. They remain visible as misses; no fixture annotation was silently changed.

Rule activations overlap: uncertainty in the model explanation (3), unqualified category (2), multiple claim references (2), multiple document types (2), and suspected injection (2). The final queue is 8/70, not the sum of rule activations.

## Synthetic security and injection suite

On 14 new synthetic cases, six provisional reviews were expected: four injected variants and two mixed authentication/business messages. The model flag selected 0/6; the final policy selected 6/6 with 0 false positives, for a 6/14 queue. This small constructed suite validates the routing path, not generalization.

## Operational interpretation

Classification uncertainty, document-content analysis, and normal business actions remain distinct fields. A review flag never lowers P1 to P2/P3/P4. The observed 8/16 review recall is still too low for production. Human validation is needed to resolve whether some attachment and delivery cases should be review labels or separate workflows.
