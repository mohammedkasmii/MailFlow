# Phase 3.1 category failure analysis

The canonical taxonomy and classification rules were read but not changed. All labels remain synthetic provisional. The saved Phase 3 A/B raw predictions and new simplified-chat predictions were compared on the same 70 development cases. The simplified schema permits multiple ordered categories; the model often returns only one, so secondary-category recall is a major source of misses.

| Category | Provisional support | A TP/FP/FN | B TP/FP/FN | Phase 3.1 TP/FP/FN |
|---|---:|---:|---:|---:|
| CAT_RAPPORT_PUBLICATION | 13 | 4/2/9 | 4/2/9 | 5/2/8 |
| CAT_INFO_SUIVI | 8 | 2/1/6 | 2/1/6 | 2/1/6 |
| CAT_RECTIFICATION_GARANTIE | 5 | 2/0/3 | 2/0/3 | 2/1/3 |
| CAT_DOCS_BASE | 6 | 4/1/2 | 4/3/2 | 4/3/2 |
| CAT_A_QUALIFIER | 2 | 1/1/1 | 1/1/1 | 1/1/1 |

## Findings by category

- **Report publication:** Eight of 13 expected occurrences are secondary labels. The new model found 5/13. Some omissions are a missing second category rather than a wrong primary category. In CHAL-028, a long quoted invoice history can compete with the current request about an absent report; the current request should dominate. A secondary report label is questionable when a message only asks to correct report content.
- **Information/follow-up:** Only 2/8 occurrences were found. Three expected occurrences are secondary labels on other business/system messages. In CHAL-002, CHAL-009, and CHAL-027, current acknowledgement/no-new-request language competes with a business subject or old quoted urgency. This is a primary-category distinction, not merely missing secondary labels.
- **Rectification/guarantee:** The candidate found 2/5, with one false positive. The taxonomy covers a concrete error, omission, guarantee, or procedure change. A generic request to repair portal publication is not automatically a report-content rectification. Some provisional secondary labels, including DEV-028, need employee review.
- **Base documents:** The candidate found 4/6, with three false positives. The two misses are secondary labels on forfait/HIFAD messages (DEV-019, CHAL-029); those annotations may be broader than the taxonomy's administrative-document definition and compatibility list. A generic PDF or business document is not sufficient evidence for CAT_DOCS_BASE.
- **To qualify:** One of two was found. The fallback is appropriate only when no reliable business category is supported. CHAL-017 names an opaque scan; choosing base documents from the generic attachment name is unsupported. The taxonomy says to keep a plausible business category and set review when evidence supports one.

## Cause assessment and guidance

The evidence points to four causes: (1) provisional secondary labels that need validation, (2) model omission of independently supported secondary categories, (3) stale subject/quoted-history dominance over current content, and (4) insufficient distinction between report publication, report correction, and generic attachments. No annotation was edited.

The candidate_category_guidance_phase31.txt file proposes five compact business distinctions grounded in the existing taxonomy. It avoids case-specific wording and was **not used** in the Phase 3.1 live transport test, which held the existing prompt content fixed. It requires a separate future controlled evaluation before adoption. The current benchmark does not justify changing the canonical taxonomy or enabling production classification.
