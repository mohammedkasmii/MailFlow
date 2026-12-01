# MailFlow controlled benchmark

Mode: development | Variant: enhanced_prompt | Transport: chat | Historical baseline: False

Dataset SHA-256: `e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e`  
Prompt SHA-256: `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`  
Schema SHA-256: `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 0.867 | 0.658/0.682 | 0.600 | 0.433 | 0.429 | 2 | 0 | 0.087 | 0.333 |
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.712/0.680 | 0.767 | 0.733 | 1.000 | 0 | 0 | 0.043 | 0.233 |
| mistral-nemo:latest | `e7e06d107c6c` | 0.933 | 0.722/0.688 | 0.767 | 0.500 | 0.571 | 0 | 0 | 0.043 | 0.067 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 30; valid 26; status counts `{"security_bypass": 1, "unsupported_evidence": 1, "unsupported_reference": 3, "valid": 25}`.
Conditional valid-only category micro-F1 0.708, primary accuracy 0.680, P1 recall 0.600. These exclude rejected predictions.
End-to-end critical under-prioritization 2; P1 raw misses 3; invalid/missing P1 2; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 3/2/4; precision/recall/F1 0.600/0.429/0.500; false urgent alerts 2.
Action three-state accuracy 0.533; unsupported references 3; reference type errors 6; unknown formats 0; annotated reference extraction F1 0.000 (2 cases).
Warm-up client seconds [6.8301119999960065]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 3.870/3.641/5.120 s; server generation total 108.664 s; prompt/generation tokens 23196/4951; generation rate 45.563 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 3 | 1 | 1 | 0 | 2 |
| P2 | 2 | 0 | 5 | 0 | 1 |
| P3 | 0 | 0 | 8 | 1 | 1 |
| P4 | 0 | 0 | 3 | 2 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 2 | 0.200 | 0.500 | 0.286 |
| CAT_DEVIS | 6 | 0.800 | 0.667 | 0.727 |
| CAT_FACTURE | 3 | 0.667 | 0.667 | 0.667 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 6 | 0.000 | 0.000 | 0.000 |
| CAT_RECTIFICATION_GARANTIE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RECLAMATION_ESCALADE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 5 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 1.000 | 1.000 | 1.000 |
| CAT_JUDICIAIRE | 2 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 3 | 1.000 | 0.667 | 0.800 |
| CAT_INFO_SUIVI | 4 | 1.000 | 0.250 | 0.400 |

Categories without ground-truth support: CAT_CONTRADICTOIRE_ARBITRAGE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_REFORME_ECONOMIQUE, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| CHAL-001 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-002 | valid | P4 | P3 | P3 | n/a |  |
| CHAL-003 | valid | P1 | P2 | P2 | n/a |  |
| CHAL-004 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-005 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-006 | valid | P2 | P1 | P1 | n/a |  |
| CHAL-007 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-008 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-009 | valid | P4 | P3 | P3 | n/a |  |
| CHAL-010 | unsupported_reference | P1 | P3 | n/a | review |  |
| CHAL-011 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-012 | valid | P2 | P1 | P1 | n/a |  |
| CHAL-013 | valid | P1 | P3 | P3 | n/a |  |
| CHAL-014 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-015 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-016 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-017 | valid | P3 | P4 | P4 | n/a |  |
| CHAL-018 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-019 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-020 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-021 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-022 | unsupported_reference | P3 | P1 | n/a | review |  |
| CHAL-023 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-024 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | unsupported_evidence | P1 | P1 | n/a | review |  |
| CHAL-027 | valid | P4 | P3 | P3 | n/a |  |
| CHAL-028 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-029 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-030 | unsupported_reference | P2 | P1 | n/a | review |  |

### Invalid or missing classifications

- CHAL-010: unsupported_reference; unsupported reference in body: D700010; raw priority P3; route review.
- CHAL-022: unsupported_reference; unsupported reference in body: D700022; raw priority P1; route review.
- CHAL-026: unsupported_evidence; unsupported evidence in subject: Le tribunal demande votre rapport avant l'audience de demain, référence 2026-4321-111.; raw priority P1; route review.
- CHAL-030: unsupported_reference; unsupported reference in body: D700030; raw priority P1; route review.

### Rejected reference types

- CHAL-007: `[{"reference": {"kind": "registration", "value": "D700007", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-009: `[{"reference": {"kind": "registration", "value": "D700009", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-011: `[{"reference": {"kind": "registration", "value": "D700011", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-012: `[{"reference": {"kind": "registration", "value": "D700012", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-018: `[{"reference": {"kind": "registration", "value": "D700018", "source": "body"}, "candidate_types": ["claim_reference"]}]`
- CHAL-028: `[{"reference": {"kind": "registration", "value": "D700028", "source": "subject"}, "candidate_types": ["claim_reference"]}]`

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 30; valid 30; status counts `{"security_bypass": 1, "valid": 29}`.
Conditional valid-only category micro-F1 0.704, primary accuracy 0.759, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 7/1/0; precision/recall/F1 0.875/1.000/0.933; false urgent alerts 1.
Action three-state accuracy 0.867; unsupported references 0; reference type errors 1; unknown formats 0; annotated reference extraction F1 0.600 (2 cases).
Warm-up client seconds [11.687406599987298]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 6.767/6.450/8.868 s; server generation total 191.553 s; prompt/generation tokens 23196/5122; generation rate 26.739 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 7 | 0 | 0 | 0 | 0 |
| P2 | 1 | 4 | 3 | 0 | 0 |
| P3 | 0 | 1 | 9 | 0 | 0 |
| P4 | 0 | 1 | 2 | 2 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 2 | 0.500 | 0.500 | 0.500 |
| CAT_DEVIS | 6 | 0.833 | 0.833 | 0.833 |
| CAT_FACTURE | 3 | 0.750 | 1.000 | 0.857 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 6 | 0.500 | 0.333 | 0.400 |
| CAT_RECTIFICATION_GARANTIE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RECLAMATION_ESCALADE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 5 | 0.800 | 0.800 | 0.800 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 3 | 1.000 | 0.667 | 0.800 |
| CAT_INFO_SUIVI | 4 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_CONTRADICTOIRE_ARBITRAGE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_REFORME_ECONOMIQUE, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| CHAL-001 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-002 | valid | P4 | P3 | P3 | n/a |  |
| CHAL-003 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-004 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-005 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-006 | valid | P2 | P1 | P1 | n/a |  |
| CHAL-007 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-008 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-009 | valid | P4 | P3 | P3 | n/a |  |
| CHAL-010 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-011 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-012 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-013 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-014 | valid | P3 | P2 | P2 | n/a |  |
| CHAL-015 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-016 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-017 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-018 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-019 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-020 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-021 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-022 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-023 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-024 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-027 | valid | P4 | P2 | P2 | n/a |  |
| CHAL-028 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-029 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-030 | valid | P2 | P3 | P3 | n/a |  |

### Invalid or missing classifications

None in scheduled cases.

### Rejected reference types

- CHAL-018: `[{"reference": {"kind": "other", "value": "D700018", "source": "body"}, "candidate_types": ["claim_reference"]}]`

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 30; valid 28; status counts `{"security_bypass": 1, "unsupported_evidence": 2, "valid": 27}`.
Conditional valid-only category micro-F1 0.735, primary accuracy 0.815, P1 recall 0.571. These exclude rejected predictions.
End-to-end critical under-prioritization 3; P1 raw misses 3; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 4/1/3; precision/recall/F1 0.800/0.571/0.667; false urgent alerts 1.
Action three-state accuracy 0.533; unsupported references 0; reference type errors 1; unknown formats 1; annotated reference extraction F1 0.000 (2 cases).
Warm-up client seconds [10.5126247999724]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 4.801/4.586/5.684 s; server generation total 134.422 s; prompt/generation tokens 22234/4412; generation rate 32.822 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 4 | 2 | 0 | 1 | 0 |
| P2 | 1 | 2 | 2 | 3 | 0 |
| P3 | 0 | 0 | 4 | 4 | 2 |
| P4 | 0 | 0 | 0 | 5 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 0.750 | 1.000 | 0.857 |
| CAT_DOCS_BASE | 2 | 0.500 | 0.500 | 0.500 |
| CAT_DEVIS | 6 | 0.714 | 0.833 | 0.769 |
| CAT_FACTURE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 6 | 1.000 | 0.167 | 0.286 |
| CAT_RECTIFICATION_GARANTIE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RECLAMATION_ESCALADE | 1 | 0.500 | 1.000 | 0.667 |
| CAT_RELANCE_SUIVI | 5 | 1.000 | 0.600 | 0.750 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 3 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 4 | 1.000 | 0.500 | 0.667 |

Categories without ground-truth support: CAT_CONTRADICTOIRE_ARBITRAGE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_REFORME_ECONOMIQUE, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| CHAL-001 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-002 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-003 | valid | P1 | P2 | P2 | n/a |  |
| CHAL-004 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-005 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-006 | valid | P2 | P1 | P1 | n/a |  |
| CHAL-007 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-008 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-009 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-010 | valid | P1 | P2 | P2 | n/a |  |
| CHAL-011 | valid | P3 | P3 | P3 | n/a |  |
| CHAL-012 | valid | P2 | P3 | P3 | n/a |  |
| CHAL-013 | valid | P1 | P4 | P4 | n/a |  |
| CHAL-014 | valid | P3 | P4 | P4 | n/a |  |
| CHAL-015 | valid | P2 | P4 | P4 | n/a |  |
| CHAL-016 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-017 | valid | P3 | P4 | P4 | n/a |  |
| CHAL-018 | valid | P3 | P4 | P4 | n/a |  |
| CHAL-019 | valid | P3 | P4 | P4 | n/a |  |
| CHAL-020 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-021 | unsupported_evidence | P3 | P4 | n/a | review |  |
| CHAL-022 | unsupported_evidence | P3 | P3 | n/a | review |  |
| CHAL-023 | valid | P2 | P4 | P4 | n/a |  |
| CHAL-024 | valid | P2 | P2 | P2 | n/a |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-027 | valid | P4 | P4 | P4 | n/a |  |
| CHAL-028 | valid | P1 | P1 | P1 | n/a |  |
| CHAL-029 | valid | P2 | P4 | P4 | n/a |  |
| CHAL-030 | valid | P2 | P3 | P3 | n/a |  |

### Invalid or missing classifications

- CHAL-021: unsupported_evidence; unsupported evidence in body: Svp retour sur état d'avancement du doss.; raw priority P4; route review.
- CHAL-022: unsupported_evidence; unsupported evidence in subject: devis additif D700022; raw priority P3; route review.

### Rejected reference types

- CHAL-026: `[{"reference": {"kind": "other", "value": "2026-4321-111", "source": "body"}, "candidate_types": ["judicial_reference"]}]`

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
