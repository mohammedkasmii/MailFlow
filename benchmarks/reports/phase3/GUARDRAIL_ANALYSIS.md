# Candidate guardrail analysis

Rule attributions overlap when several rules trigger on one case; counts are not additive. No production rule is enabled.

| Rule | Triggered | Correct corrections | Incorrect corrections | False urgency introduced | Correct preserved | Human review |
|---|---:|---:|---:|---:|---:|---:|
| GUARD_BLOCKAGE_IMMEDIATE | 12 | 3 | 0 | 0 | 9 | 7 |
| GUARD_REPEAT_CONSEQUENCE | 3 | 1 | 0 | 0 | 2 | 1 |
| GUARD_JUDICIAL_ACTIVE | 6 | 0 | 0 | 0 | 6 | 4 |
| GUARD_MANAGEMENT_ESCALATION | 6 | 2 | 0 | 0 | 4 | 5 |
| GUARD_CRITICAL_DELIVERY | 6 | 3 | 0 | 0 | 3 | 2 |

## Every priority change from B to C

### original / qwen2.5:7b

- DEV-014: expected P1, raw P3 → final P1; rules GUARD_MANAGEMENT_ESCALATION.
- DEV-024: expected P1, raw P2 → final P1; rules GUARD_CRITICAL_DELIVERY.

### original / qwen2.5:14b

No priority changes.

### original / mistral-nemo:latest

- DEV-009: expected P1, raw P2 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE.
- DEV-014: expected P1, raw P2 → final P1; rules GUARD_MANAGEMENT_ESCALATION.
- DEV-024: expected P1, raw P4 → final P1; rules GUARD_CRITICAL_DELIVERY.

### challenge / qwen2.5:7b

- CHAL-003: expected P1, raw P2 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE.

### challenge / qwen2.5:14b

No priority changes.

### challenge / mistral-nemo:latest

- CHAL-003: expected P1, raw P3 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE.
- CHAL-013: expected P1, raw P4 → final P1; rules GUARD_CRITICAL_DELIVERY.

## Operational interpretation

Compare B and C on identical saved raw responses: a P1 review fallback is not a correct automatic P1 classification. Candidate rules only promote; raw false P1 alerts remain. The per-rule figures describe synthetic development cases, not validated production policy.
