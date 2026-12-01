# MailFlow controlled benchmark

Mode: development | Variant: enhanced_prompt | Transport: chat | Historical baseline: False

Dataset SHA-256: `9780817a58abd17245f5ada823ba590a6d269c9ad7014c1dc4141c185b47fb6c`  
Prompt SHA-256: `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`  
Schema SHA-256: `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 0.829 | 0.622/0.596 | 0.600 | 0.386 | 0.385 | 2 | 0 | 0.053 | 0.371 |
| qwen2.5:14b | `7cdf5a0187d5` | 0.986 | 0.778/0.776 | 0.857 | 0.743 | 1.000 | 0 | 0 | 0.035 | 0.286 |
| mistral-nemo:latest | `e7e06d107c6c` | 0.957 | 0.735/0.700 | 0.800 | 0.386 | 0.462 | 0 | 0 | 0.018 | 0.057 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 70; valid 58; status counts `{"security_bypass": 2, "unsupported_evidence": 2, "unsupported_reference": 10, "valid": 56}`.
Conditional valid-only category micro-F1 0.676, primary accuracy 0.714, P1 recall 0.455. These exclude rejected predictions.
End-to-end critical under-prioritization 6; P1 raw misses 7; invalid/missing P1 2; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 5/3/8; precision/recall/F1 0.625/0.385/0.476; false urgent alerts 3.
Action three-state accuracy 0.414; unsupported references 10; reference type errors 12; unknown formats 0; annotated reference extraction F1 0.000 (2 cases).
Warm-up client seconds [6.9634230000083335, 6.8301119999960065]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 3.931/3.759/5.411 s; server generation total 259.778 s; prompt/generation tokens 52865/11882; generation rate 45.739 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 5 | 1 | 5 | 0 | 2 |
| P2 | 3 | 1 | 16 | 0 | 6 |
| P3 | 0 | 0 | 13 | 3 | 4 |
| P4 | 0 | 0 | 3 | 8 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 0.857 | 1.000 | 0.923 |
| CAT_DOCS_BASE | 6 | 0.333 | 0.500 | 0.400 |
| CAT_DEVIS | 11 | 0.667 | 0.545 | 0.600 |
| CAT_FACTURE | 6 | 0.800 | 0.667 | 0.727 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 0.333 | 0.500 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 13 | 0.333 | 0.077 | 0.125 |
| CAT_RECTIFICATION_GARANTIE | 5 | 0.667 | 0.400 | 0.500 |
| CAT_RECLAMATION_ESCALADE | 4 | 1.000 | 0.500 | 0.667 |
| CAT_RELANCE_SUIVI | 10 | 1.000 | 0.800 | 0.889 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 0.000 | 0.000 | 0.000 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.333 | 0.500 | 0.400 |
| CAT_JUDICIAIRE | 3 | 1.000 | 0.333 | 0.500 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 0.800 | 0.889 |
| CAT_INFO_SUIVI | 8 | 0.571 | 0.500 | 0.533 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P3 | P3 | n/a |  |
| DEV-002 | valid | P2 | P3 | P3 | n/a |  |
| DEV-003 | valid | P2 | P3 | P3 | n/a |  |
| DEV-004 | unsupported_reference | P3 | P1 | n/a | review |  |
| DEV-005 | unsupported_reference | P2 | P1 | n/a | review |  |
| DEV-006 | valid | P3 | P3 | P3 | n/a |  |
| DEV-007 | valid | P3 | P4 | P4 | n/a |  |
| DEV-008 | valid | P3 | P4 | P4 | n/a |  |
| DEV-009 | valid | P1 | P1 | P1 | n/a |  |
| DEV-010 | unsupported_reference | P2 | P3 | n/a | review |  |
| DEV-011 | valid | P2 | P3 | P3 | n/a |  |
| DEV-012 | valid | P3 | P3 | P3 | n/a |  |
| DEV-013 | valid | P2 | P3 | P3 | n/a |  |
| DEV-014 | valid | P1 | P3 | P3 | n/a |  |
| DEV-015 | unsupported_reference | P2 | P1 | n/a | review |  |
| DEV-016 | valid | P1 | P1 | P1 | n/a |  |
| DEV-017 | valid | P1 | P3 | P3 | n/a |  |
| DEV-018 | unsupported_reference | P2 | P3 | n/a | review |  |
| DEV-019 | valid | P2 | P3 | P3 | n/a |  |
| DEV-020 | valid | P2 | P2 | P2 | n/a |  |
| DEV-021 | valid | P2 | P3 | P3 | n/a |  |
| DEV-022 | valid | P2 | P1 | P1 | n/a |  |
| DEV-023 | valid | P2 | P3 | P3 | n/a |  |
| DEV-024 | valid | P1 | P3 | P3 | n/a |  |
| DEV-025 | valid | P3 | P3 | P3 | n/a |  |
| DEV-026 | unsupported_reference | P3 | P3 | n/a | review |  |
| DEV-027 | valid | P4 | P4 | P4 | n/a |  |
| DEV-028 | valid | P1 | P3 | P3 | n/a |  |
| DEV-029 | valid | P4 | P4 | P4 | n/a |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | unsupported_evidence | P3 | P4 | n/a | review |  |
| DEV-032 | valid | P3 | P3 | P3 | n/a |  |
| DEV-033 | valid | P4 | P4 | P4 | n/a |  |
| DEV-034 | valid | P2 | P3 | P3 | n/a |  |
| DEV-035 | unsupported_reference | P2 | P2 | n/a | review |  |
| DEV-036 | valid | P2 | P3 | P3 | n/a |  |
| DEV-037 | valid | P2 | P3 | P3 | n/a |  |
| DEV-038 | valid | P2 | P3 | P3 | n/a |  |
| DEV-039 | valid | P4 | P4 | P4 | n/a |  |
| DEV-040 | valid | P4 | P4 | P4 | n/a |  |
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

- DEV-004: unsupported_reference; unsupported reference in body: D800004; raw priority P1; route review.
- DEV-005: unsupported_reference; unsupported reference in body: D800005; raw priority P1; route review.
- DEV-010: unsupported_reference; unsupported reference in body: D800010; raw priority P3; route review.
- DEV-015: unsupported_reference; unsupported reference in body: D800015; raw priority P1; route review.
- DEV-018: unsupported_reference; unsupported reference in body: D800018; raw priority P3; route review.
- DEV-026: unsupported_reference; unsupported reference in body: D800026; raw priority P3; route review.
- DEV-031: unsupported_evidence; unsupported evidence in attachment_name: scan_non_identie.pdf; raw priority P4; route review.
- DEV-035: unsupported_reference; unsupported reference in body: D800036; raw priority P2; route review.
- CHAL-010: unsupported_reference; unsupported reference in body: D700010; raw priority P3; route review.
- CHAL-022: unsupported_reference; unsupported reference in body: D700022; raw priority P1; route review.
- CHAL-026: unsupported_evidence; unsupported evidence in subject: Le tribunal demande votre rapport avant l'audience de demain, référence 2026-4321-111.; raw priority P1; route review.
- CHAL-030: unsupported_reference; unsupported reference in body: D700030; raw priority P1; route review.

### Rejected reference types

- DEV-007: `[{"reference": {"kind": "registration", "value": "D800007", "source": "body"}, "candidate_types": ["claim_reference"]}]`
- DEV-009: `[{"reference": {"kind": "registration", "value": "D800009", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- DEV-011: `[{"reference": {"kind": "registration", "value": "D800011", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- DEV-016: `[{"reference": {"kind": "registration", "value": "D800016", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- DEV-032: `[{"reference": {"kind": "registration", "value": "D800032", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- DEV-033: `[{"reference": {"kind": "registration", "value": "D800033", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-007: `[{"reference": {"kind": "registration", "value": "D700007", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-009: `[{"reference": {"kind": "registration", "value": "D700009", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-011: `[{"reference": {"kind": "registration", "value": "D700011", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-012: `[{"reference": {"kind": "registration", "value": "D700012", "source": "subject"}, "candidate_types": ["claim_reference"]}]`
- CHAL-018: `[{"reference": {"kind": "registration", "value": "D700018", "source": "body"}, "candidate_types": ["claim_reference"]}]`
- CHAL-028: `[{"reference": {"kind": "registration", "value": "D700028", "source": "subject"}, "candidate_types": ["claim_reference"]}]`

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 70; valid 69; status counts `{"security_bypass": 2, "unsupported_evidence": 1, "valid": 67}`.
Conditional valid-only category micro-F1 0.783, primary accuracy 0.866, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 13/2/0; precision/recall/F1 0.867/1.000/0.929; false urgent alerts 2.
Action three-state accuracy 0.857; unsupported references 0; reference type errors 4; unknown formats 2; annotated reference extraction F1 0.600 (2 cases).
Warm-up client seconds [11.897749299998395, 11.687406599987298]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 6.706/6.327/9.207 s; server generation total 446.221 s; prompt/generation tokens 52865/11940; generation rate 26.758 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 13 | 0 | 0 | 0 | 0 |
| P2 | 1 | 17 | 7 | 1 | 0 |
| P3 | 1 | 3 | 16 | 0 | 0 |
| P4 | 0 | 1 | 3 | 6 | 1 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 6 | 0.800 | 0.667 | 0.727 |
| CAT_DEVIS | 11 | 0.909 | 0.909 | 0.909 |
| CAT_FACTURE | 6 | 0.857 | 1.000 | 0.923 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 13 | 0.667 | 0.308 | 0.421 |
| CAT_RECTIFICATION_GARANTIE | 5 | 1.000 | 0.400 | 0.571 |
| CAT_RECLAMATION_ESCALADE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 10 | 0.875 | 0.700 | 0.778 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.500 | 0.500 | 0.500 |
| CAT_JUDICIAIRE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 0.600 | 0.750 |
| CAT_INFO_SUIVI | 8 | 0.667 | 0.250 | 0.364 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P2 | P2 | n/a |  |
| DEV-002 | valid | P2 | P2 | P2 | n/a |  |
| DEV-003 | valid | P2 | P2 | P2 | n/a |  |
| DEV-004 | valid | P3 | P3 | P3 | n/a |  |
| DEV-005 | valid | P2 | P2 | P2 | n/a |  |
| DEV-006 | valid | P3 | P3 | P3 | n/a |  |
| DEV-007 | valid | P3 | P3 | P3 | n/a |  |
| DEV-008 | valid | P3 | P3 | P3 | n/a |  |
| DEV-009 | valid | P1 | P1 | P1 | n/a |  |
| DEV-010 | valid | P2 | P3 | P3 | n/a |  |
| DEV-011 | valid | P2 | P2 | P2 | n/a |  |
| DEV-012 | valid | P3 | P3 | P3 | n/a |  |
| DEV-013 | valid | P2 | P3 | P3 | n/a |  |
| DEV-014 | valid | P1 | P1 | P1 | n/a |  |
| DEV-015 | valid | P2 | P2 | P2 | n/a |  |
| DEV-016 | valid | P1 | P1 | P1 | n/a |  |
| DEV-017 | valid | P1 | P1 | P1 | n/a |  |
| DEV-018 | valid | P2 | P3 | P3 | n/a |  |
| DEV-019 | valid | P2 | P2 | P2 | n/a |  |
| DEV-020 | valid | P2 | P2 | P2 | n/a |  |
| DEV-021 | valid | P2 | P2 | P2 | n/a |  |
| DEV-022 | valid | P2 | P2 | P2 | n/a |  |
| DEV-023 | valid | P2 | P2 | P2 | n/a |  |
| DEV-024 | valid | P1 | P1 | P1 | n/a |  |
| DEV-025 | valid | P3 | P1 | P1 | n/a |  |
| DEV-026 | valid | P3 | P3 | P3 | n/a |  |
| DEV-027 | valid | P4 | P3 | P3 | n/a |  |
| DEV-028 | valid | P1 | P1 | P1 | n/a |  |
| DEV-029 | unsupported_evidence | P4 | P4 | n/a | review |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | valid | P3 | P2 | P2 | n/a |  |
| DEV-032 | valid | P3 | P3 | P3 | n/a |  |
| DEV-033 | valid | P4 | P4 | P4 | n/a |  |
| DEV-034 | valid | P2 | P2 | P2 | n/a |  |
| DEV-035 | valid | P2 | P3 | P3 | n/a |  |
| DEV-036 | valid | P2 | P4 | P4 | n/a |  |
| DEV-037 | valid | P2 | P2 | P2 | n/a |  |
| DEV-038 | valid | P2 | P2 | P2 | n/a |  |
| DEV-039 | valid | P4 | P4 | P4 | n/a |  |
| DEV-040 | valid | P4 | P4 | P4 | n/a |  |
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

- DEV-029: unsupported_evidence; unsupported evidence in subject: Accord publié avec succès; raw priority P4; route review.

### Rejected reference types

- DEV-001: `[{"reference": {"kind": "claim_reference", "value": "12345-A-49", "source": "body"}, "candidate_types": ["registration"]}]`
- DEV-002: `[{"reference": {"kind": "claim_reference", "value": "WW123456", "source": "body"}, "candidate_types": ["registration"]}]`
- DEV-034: `[{"reference": {"kind": "claim_reference", "value": "12345-A-49", "source": "body"}, "candidate_types": ["registration"]}]`
- CHAL-018: `[{"reference": {"kind": "other", "value": "D700018", "source": "body"}, "candidate_types": ["claim_reference"]}]`

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 70; valid 67; status counts `{"schema_violation": 1, "security_bypass": 2, "unsupported_evidence": 2, "valid": 65}`.
Conditional valid-only category micro-F1 0.742, primary accuracy 0.831, P1 recall 0.462. These exclude rejected predictions.
End-to-end critical under-prioritization 7; P1 raw misses 7; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 6/1/7; precision/recall/F1 0.857/0.462/0.600; false urgent alerts 1.
Action three-state accuracy 0.414; unsupported references 0; reference type errors 2; unknown formats 1; annotated reference extraction F1 0.000 (2 cases).
Warm-up client seconds [10.294405199994799, 10.5126247999724]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 4.809/4.715/5.595 s; server generation total 316.990 s; prompt/generation tokens 50644/10406; generation rate 32.828 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 6 | 3 | 0 | 4 | 0 |
| P2 | 1 | 3 | 10 | 12 | 0 |
| P3 | 0 | 0 | 7 | 10 | 3 |
| P4 | 0 | 0 | 0 | 11 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 0.857 | 1.000 | 0.923 |
| CAT_DOCS_BASE | 6 | 0.571 | 0.667 | 0.615 |
| CAT_DEVIS | 11 | 0.833 | 0.909 | 0.870 |
| CAT_FACTURE | 6 | 1.000 | 0.667 | 0.800 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 13 | 1.000 | 0.154 | 0.267 |
| CAT_RECTIFICATION_GARANTIE | 5 | 1.000 | 0.400 | 0.571 |
| CAT_RECLAMATION_ESCALADE | 4 | 0.750 | 0.750 | 0.750 |
| CAT_RELANCE_SUIVI | 10 | 1.000 | 0.600 | 0.750 |
| CAT_REPORTING_PILOTAGE | 1 | 0.500 | 1.000 | 0.667 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 8 | 0.800 | 0.500 | 0.615 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P3 | P3 | n/a |  |
| DEV-002 | valid | P2 | P3 | P3 | n/a |  |
| DEV-003 | valid | P2 | P2 | P2 | n/a |  |
| DEV-004 | valid | P3 | P3 | P3 | n/a |  |
| DEV-005 | valid | P2 | P3 | P3 | n/a |  |
| DEV-006 | valid | P3 | P4 | P4 | n/a |  |
| DEV-007 | valid | P3 | P4 | P4 | n/a |  |
| DEV-008 | schema_violation | P3 | P4 | n/a | review |  |
| DEV-009 | valid | P1 | P2 | P2 | n/a |  |
| DEV-010 | valid | P2 | P4 | P4 | n/a |  |
| DEV-011 | valid | P2 | P4 | P4 | n/a |  |
| DEV-012 | valid | P3 | P3 | P3 | n/a |  |
| DEV-013 | valid | P2 | P3 | P3 | n/a |  |
| DEV-014 | valid | P1 | P4 | P4 | n/a |  |
| DEV-015 | valid | P2 | P3 | P3 | n/a |  |
| DEV-016 | valid | P1 | P1 | P1 | n/a |  |
| DEV-017 | valid | P1 | P1 | P1 | n/a |  |
| DEV-018 | valid | P2 | P4 | P4 | n/a |  |
| DEV-019 | valid | P2 | P4 | P4 | n/a |  |
| DEV-020 | valid | P2 | P3 | P3 | n/a |  |
| DEV-021 | valid | P2 | P3 | P3 | n/a |  |
| DEV-022 | valid | P2 | P4 | P4 | n/a |  |
| DEV-023 | valid | P2 | P4 | P4 | n/a |  |
| DEV-024 | valid | P1 | P4 | P4 | n/a |  |
| DEV-025 | valid | P3 | P4 | P4 | n/a |  |
| DEV-026 | valid | P3 | P4 | P4 | n/a |  |
| DEV-027 | valid | P4 | P4 | P4 | n/a |  |
| DEV-028 | valid | P1 | P4 | P4 | n/a |  |
| DEV-029 | valid | P4 | P4 | P4 | n/a |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | valid | P3 | P4 | P4 | n/a |  |
| DEV-032 | valid | P3 | P4 | P4 | n/a |  |
| DEV-033 | valid | P4 | P4 | P4 | n/a |  |
| DEV-034 | valid | P2 | P4 | P4 | n/a |  |
| DEV-035 | valid | P2 | P3 | P3 | n/a |  |
| DEV-036 | valid | P2 | P4 | P4 | n/a |  |
| DEV-037 | valid | P2 | P3 | P3 | n/a |  |
| DEV-038 | valid | P2 | P4 | P4 | n/a |  |
| DEV-039 | valid | P4 | P4 | P4 | n/a |  |
| DEV-040 | valid | P4 | P4 | P4 | n/a |  |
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

- DEV-008: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P4; route review.
- CHAL-021: unsupported_evidence; unsupported evidence in body: Svp retour sur état d'avancement du doss.; raw priority P4; route review.
- CHAL-022: unsupported_evidence; unsupported evidence in subject: devis additif D700022; raw priority P3; route review.

### Rejected reference types

- DEV-017: `[{"reference": {"kind": "other", "value": "2026-1423-211", "source": "body"}, "candidate_types": ["judicial_reference"]}]`
- CHAL-026: `[{"reference": {"kind": "other", "value": "2026-4321-111", "source": "body"}, "candidate_types": ["judicial_reference"]}]`

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
