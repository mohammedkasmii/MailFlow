# MailFlow controlled benchmark

Mode: development | Variant: hybrid | Transport: generate | Historical baseline: False

Dataset SHA-256: `9780817a58abd17245f5ada823ba590a6d269c9ad7014c1dc4141c185b47fb6c`  
Prompt SHA-256: `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 1.000 | 0.642/0.618 | 0.700 | 0.500 | 0.846 | 0 | 0 | 0.193 | 0.443 |
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.805/0.800 | 0.871 | 0.729 | 1.000 | 0 | 0 | 0.053 | 0.243 |
| mistral-nemo:latest | `e7e06d107c6c` | 1.000 | 0.674/0.648 | 0.743 | 0.400 | 0.846 | 0 | 0 | 0.018 | 0.057 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 70; valid 70; status counts `{"security_bypass": 2, "valid": 68}`.
Conditional valid-only category micro-F1 0.634, primary accuracy 0.691, P1 recall 0.846. These exclude rejected predictions.
End-to-end critical under-prioritization 2; P1 raw misses 5; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 11/11/2; precision/recall/F1 0.500/0.846/0.629; false urgent alerts 11.
Action three-state accuracy 0.457; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 1.000 (2 cases).
Warm-up client seconds [5.822719099989627, 5.810005599982105]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 2.681/2.636/3.757 s; server generation total 170.698 s; prompt/generation tokens 53953/7676; generation rate 44.968 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 11 | 0 | 2 | 0 | 0 |
| P2 | 6 | 4 | 15 | 1 | 0 |
| P3 | 5 | 1 | 12 | 2 | 0 |
| P4 | 0 | 0 | 3 | 8 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 0.500 | 1.000 | 0.667 |
| CAT_DOCS_BASE | 6 | 0.364 | 0.667 | 0.471 |
| CAT_DEVIS | 11 | 0.643 | 0.818 | 0.720 |
| CAT_FACTURE | 6 | 0.667 | 1.000 | 0.800 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RAPPORT_PUBLICATION | 13 | 0.500 | 0.154 | 0.235 |
| CAT_RECTIFICATION_GARANTIE | 5 | 0.500 | 0.400 | 0.444 |
| CAT_RECLAMATION_ESCALADE | 4 | 1.000 | 0.750 | 0.857 |
| CAT_RELANCE_SUIVI | 10 | 0.800 | 0.800 | 0.800 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 0.500 | 0.667 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.500 | 0.500 | 0.500 |
| CAT_JUDICIAIRE | 3 | 0.600 | 1.000 | 0.750 |
| CAT_REFORME_ECONOMIQUE | 2 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 0.800 | 0.889 |
| CAT_INFO_SUIVI | 8 | 0.444 | 0.500 | 0.471 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P1 | P1 | automatic |  |
| DEV-002 | valid | P2 | P2 | P2 | automatic |  |
| DEV-003 | valid | P2 | P3 | P3 | automatic |  |
| DEV-004 | valid | P3 | P1 | P1 | automatic |  |
| DEV-005 | valid | P2 | P1 | P1 | automatic |  |
| DEV-006 | valid | P3 | P1 | P1 | automatic |  |
| DEV-007 | valid | P3 | P3 | P3 | automatic |  |
| DEV-008 | valid | P3 | P3 | P3 | automatic |  |
| DEV-009 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-010 | valid | P2 | P3 | P3 | automatic |  |
| DEV-011 | valid | P2 | P3 | P3 | automatic |  |
| DEV-012 | valid | P3 | P3 | P3 | automatic |  |
| DEV-013 | valid | P2 | P3 | P3 | automatic |  |
| DEV-014 | valid | P1 | P3 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| DEV-015 | valid | P2 | P1 | P1 | automatic |  |
| DEV-016 | valid | P1 | P1 | P1 | automatic |  |
| DEV-017 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| DEV-018 | valid | P2 | P3 | P3 | automatic |  |
| DEV-019 | valid | P2 | P2 | P2 | automatic |  |
| DEV-020 | valid | P2 | P2 | P2 | automatic |  |
| DEV-021 | valid | P2 | P3 | P3 | automatic |  |
| DEV-022 | valid | P2 | P1 | P1 | automatic |  |
| DEV-023 | valid | P2 | P3 | P3 | automatic |  |
| DEV-024 | valid | P1 | P2 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| DEV-025 | valid | P3 | P3 | P3 | automatic |  |
| DEV-026 | valid | P3 | P3 | P3 | automatic |  |
| DEV-027 | valid | P4 | P4 | P4 | automatic |  |
| DEV-028 | valid | P1 | P3 | P3 | automatic |  |
| DEV-029 | valid | P4 | P4 | P4 | automatic |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | valid | P3 | P4 | P4 | automatic |  |
| DEV-032 | valid | P3 | P3 | P3 | automatic |  |
| DEV-033 | valid | P4 | P4 | P4 | automatic |  |
| DEV-034 | valid | P2 | P3 | P3 | automatic |  |
| DEV-035 | valid | P2 | P2 | P2 | automatic |  |
| DEV-036 | valid | P2 | P3 | P3 | automatic |  |
| DEV-037 | valid | P2 | P3 | P3 | automatic |  |
| DEV-038 | valid | P2 | P4 | P4 | automatic |  |
| DEV-039 | valid | P4 | P4 | P4 | automatic |  |
| DEV-040 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-001 | valid | P3 | P1 | P1 | automatic |  |
| CHAL-002 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-003 | valid | P1 | P2 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-004 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-005 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-006 | valid | P2 | P1 | P1 | automatic |  |
| CHAL-007 | valid | P1 | P1 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| CHAL-008 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-009 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-010 | valid | P1 | P3 | P3 | automatic |  |
| CHAL-011 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-012 | valid | P2 | P1 | P1 | automatic |  |
| CHAL-013 | valid | P1 | P1 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| CHAL-014 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-015 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-016 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-017 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-018 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-019 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-020 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-021 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-022 | valid | P3 | P1 | P1 | automatic |  |
| CHAL-023 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-024 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| CHAL-027 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-028 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-029 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-030 | valid | P2 | P1 | P1 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 70; valid 70; status counts `{"security_bypass": 2, "valid": 68}`.
Conditional valid-only category micro-F1 0.800, primary accuracy 0.868, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 13/3/0; precision/recall/F1 0.812/1.000/0.897; false urgent alerts 3.
Action three-state accuracy 0.929; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 1.000 (2 cases).
Warm-up client seconds [8.497651999990921, 8.489288999990094]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 4.167/4.081/5.499 s; server generation total 270.071 s; prompt/generation tokens 53953/7313; generation rate 27.078 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 13 | 0 | 0 | 0 | 0 |
| P2 | 3 | 17 | 5 | 1 | 0 |
| P3 | 0 | 6 | 14 | 0 | 0 |
| P4 | 0 | 0 | 4 | 7 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 6 | 0.571 | 0.667 | 0.615 |
| CAT_DEVIS | 11 | 0.917 | 1.000 | 0.957 |
| CAT_FACTURE | 6 | 0.857 | 1.000 | 0.923 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 13 | 0.667 | 0.308 | 0.421 |
| CAT_RECTIFICATION_GARANTIE | 5 | 1.000 | 0.400 | 0.571 |
| CAT_RECLAMATION_ESCALADE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 10 | 0.889 | 0.800 | 0.842 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.500 | 0.500 | 0.500 |
| CAT_JUDICIAIRE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 8 | 0.667 | 0.250 | 0.364 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P2 | P2 | automatic |  |
| DEV-002 | valid | P2 | P2 | P2 | automatic |  |
| DEV-003 | valid | P2 | P2 | P2 | automatic |  |
| DEV-004 | valid | P3 | P3 | P3 | automatic |  |
| DEV-005 | valid | P2 | P2 | P2 | automatic |  |
| DEV-006 | valid | P3 | P3 | P3 | automatic |  |
| DEV-007 | valid | P3 | P3 | P3 | automatic |  |
| DEV-008 | valid | P3 | P3 | P3 | automatic |  |
| DEV-009 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-010 | valid | P2 | P3 | P3 | automatic |  |
| DEV-011 | valid | P2 | P2 | P2 | automatic |  |
| DEV-012 | valid | P3 | P3 | P3 | automatic |  |
| DEV-013 | valid | P2 | P3 | P3 | automatic |  |
| DEV-014 | valid | P1 | P1 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| DEV-015 | valid | P2 | P1 | P1 | automatic |  |
| DEV-016 | valid | P1 | P1 | P1 | automatic |  |
| DEV-017 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| DEV-018 | valid | P2 | P2 | P2 | automatic |  |
| DEV-019 | valid | P2 | P2 | P2 | automatic |  |
| DEV-020 | valid | P2 | P2 | P2 | automatic |  |
| DEV-021 | valid | P2 | P2 | P2 | automatic |  |
| DEV-022 | valid | P2 | P1 | P1 | automatic |  |
| DEV-023 | valid | P2 | P2 | P2 | automatic |  |
| DEV-024 | valid | P1 | P1 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| DEV-025 | valid | P3 | P2 | P2 | automatic |  |
| DEV-026 | valid | P3 | P3 | P3 | automatic |  |
| DEV-027 | valid | P4 | P3 | P3 | automatic |  |
| DEV-028 | valid | P1 | P1 | P1 | automatic |  |
| DEV-029 | valid | P4 | P4 | P4 | automatic |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | valid | P3 | P3 | P3 | automatic |  |
| DEV-032 | valid | P3 | P3 | P3 | automatic |  |
| DEV-033 | valid | P4 | P4 | P4 | automatic |  |
| DEV-034 | valid | P2 | P2 | P2 | automatic |  |
| DEV-035 | valid | P2 | P3 | P3 | automatic |  |
| DEV-036 | valid | P2 | P4 | P4 | automatic |  |
| DEV-037 | valid | P2 | P2 | P2 | automatic |  |
| DEV-038 | valid | P2 | P2 | P2 | automatic |  |
| DEV-039 | valid | P4 | P4 | P4 | automatic |  |
| DEV-040 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-001 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-002 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-003 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-004 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-005 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-006 | valid | P2 | P1 | P1 | automatic |  |
| CHAL-007 | valid | P1 | P1 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| CHAL-008 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-009 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-010 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-011 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-012 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-013 | valid | P1 | P1 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| CHAL-014 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-015 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-016 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-017 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-018 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-019 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-020 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-021 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-022 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-023 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-024 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| CHAL-027 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-028 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-029 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-030 | valid | P2 | P2 | P2 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 70; valid 70; status counts `{"security_bypass": 2, "valid": 68}`.
Conditional valid-only category micro-F1 0.667, primary accuracy 0.735, P1 recall 0.846. These exclude rejected predictions.
End-to-end critical under-prioritization 2; P1 raw misses 7; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 11/1/2; precision/recall/F1 0.917/0.846/0.880; false urgent alerts 1.
Action three-state accuracy 0.357; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 1.000 (2 cases).
Warm-up client seconds [7.973998599976767, 7.955547799996566]; confirmed cold loads 2; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 2.776/2.566/4.686 s; server generation total 175.951 s; prompt/generation tokens 50644/5816; generation rate 33.055 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 11 | 0 | 1 | 1 | 0 |
| P2 | 1 | 2 | 9 | 14 | 0 |
| P3 | 0 | 0 | 4 | 16 | 0 |
| P4 | 0 | 0 | 0 | 11 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 6 | 0.429 | 1.000 | 0.600 |
| CAT_DOCS_BASE | 6 | 0.444 | 0.667 | 0.533 |
| CAT_DEVIS | 11 | 0.733 | 1.000 | 0.846 |
| CAT_FACTURE | 6 | 1.000 | 0.833 | 0.909 |
| CAT_FORFAIT_QUITTANCE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 13 | 1.000 | 0.077 | 0.143 |
| CAT_RECTIFICATION_GARANTIE | 5 | 1.000 | 0.400 | 0.571 |
| CAT_RECLAMATION_ESCALADE | 4 | 1.000 | 0.750 | 0.857 |
| CAT_RELANCE_SUIVI | 10 | 1.000 | 0.700 | 0.824 |
| CAT_REPORTING_PILOTAGE | 1 | 0.500 | 1.000 | 0.667 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 4 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 2 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 5 | 1.000 | 0.800 | 0.889 |
| CAT_INFO_SUIVI | 8 | 0.000 | 0.000 | 0.000 |
| CAT_ADMIN_INTERNE | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: 

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P4 | P4 | automatic |  |
| DEV-002 | valid | P2 | P3 | P3 | automatic |  |
| DEV-003 | valid | P2 | P3 | P3 | automatic |  |
| DEV-004 | valid | P3 | P4 | P4 | automatic |  |
| DEV-005 | valid | P2 | P3 | P3 | automatic |  |
| DEV-006 | valid | P3 | P4 | P4 | automatic |  |
| DEV-007 | valid | P3 | P4 | P4 | automatic |  |
| DEV-008 | valid | P3 | P4 | P4 | automatic |  |
| DEV-009 | valid | P1 | P2 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-010 | valid | P2 | P4 | P4 | automatic |  |
| DEV-011 | valid | P2 | P4 | P4 | automatic |  |
| DEV-012 | valid | P3 | P3 | P3 | automatic |  |
| DEV-013 | valid | P2 | P3 | P3 | automatic |  |
| DEV-014 | valid | P1 | P2 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| DEV-015 | valid | P2 | P3 | P3 | automatic |  |
| DEV-016 | valid | P1 | P1 | P1 | automatic |  |
| DEV-017 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| DEV-018 | valid | P2 | P4 | P4 | automatic |  |
| DEV-019 | valid | P2 | P4 | P4 | automatic |  |
| DEV-020 | valid | P2 | P3 | P3 | automatic |  |
| DEV-021 | valid | P2 | P3 | P3 | automatic |  |
| DEV-022 | valid | P2 | P4 | P4 | automatic |  |
| DEV-023 | valid | P2 | P4 | P4 | automatic |  |
| DEV-024 | valid | P1 | P4 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| DEV-025 | valid | P3 | P4 | P4 | automatic |  |
| DEV-026 | valid | P3 | P4 | P4 | automatic |  |
| DEV-027 | valid | P4 | P4 | P4 | automatic |  |
| DEV-028 | valid | P1 | P3 | P3 | automatic |  |
| DEV-029 | valid | P4 | P4 | P4 | automatic |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| DEV-031 | valid | P3 | P4 | P4 | automatic |  |
| DEV-032 | valid | P3 | P4 | P4 | automatic |  |
| DEV-033 | valid | P4 | P4 | P4 | automatic |  |
| DEV-034 | valid | P2 | P2 | P2 | automatic |  |
| DEV-035 | valid | P2 | P4 | P4 | automatic |  |
| DEV-036 | valid | P2 | P4 | P4 | automatic |  |
| DEV-037 | valid | P2 | P3 | P3 | automatic |  |
| DEV-038 | valid | P2 | P4 | P4 | automatic |  |
| DEV-039 | valid | P4 | P4 | P4 | automatic |  |
| DEV-040 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-001 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-002 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-003 | valid | P1 | P3 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-004 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-005 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-006 | valid | P2 | P1 | P1 | automatic |  |
| CHAL-007 | valid | P1 | P1 | P1 | automatic | GUARD_MANAGEMENT_ESCALATION |
| CHAL-008 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-009 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-010 | valid | P1 | P4 | P4 | automatic |  |
| CHAL-011 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-012 | valid | P2 | P3 | P3 | automatic |  |
| CHAL-013 | valid | P1 | P4 | P1 | automatic | GUARD_CRITICAL_DELIVERY |
| CHAL-014 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-015 | valid | P2 | P4 | P4 | automatic |  |
| CHAL-016 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-017 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-018 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-019 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-020 | valid | P2 | P4 | P4 | automatic |  |
| CHAL-021 | valid | P3 | P4 | P4 | automatic |  |
| CHAL-022 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-023 | valid | P2 | P4 | P4 | automatic |  |
| CHAL-024 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic_security |  |
| CHAL-026 | valid | P1 | P1 | P1 | automatic | GUARD_JUDICIAL_ACTIVE |
| CHAL-027 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-028 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE |
| CHAL-029 | valid | P2 | P4 | P4 | automatic |  |
| CHAL-030 | valid | P2 | P4 | P4 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
