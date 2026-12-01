# MailFlow controlled benchmark

Mode: development | Variant: hybrid | Transport: generate | Historical baseline: False

Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`  
Prompt SHA-256: `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 1.000 | 0.635/0.586 | 0.725 | 0.525 | 0.833 | 0 | 0 | 0.176 | 0.375 |
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.833/0.825 | 0.950 | 0.775 | 1.000 | 0 | 0 | 0.059 | 0.250 |
| mistral-nemo:latest | `e7e06d107c6c` | 1.000 | 0.688/0.671 | 0.775 | 0.325 | 0.833 | 0 | 0 | 0.000 | 0.050 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 40; valid 40; status counts `{"security_bypass": 1, "valid": 39}`.
Conditional valid-only category micro-F1 0.627, primary accuracy 0.718, P1 recall 0.833. These exclude rejected predictions.
End-to-end critical under-prioritization 1; P1 raw misses 3; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 5/6/1; precision/recall/F1 0.455/0.833/0.588; false urgent alerts 6.
Action three-state accuracy 0.425; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [5.822719099989627]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 2.699/2.632/3.699 s; server generation total 98.594 s; prompt/generation tokens 30293/4408; generation rate 44.709 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 5 | 0 | 1 | 0 | 0 |
| P2 | 3 | 4 | 10 | 1 | 0 |
| P3 | 3 | 0 | 6 | 1 | 0 |
| P4 | 0 | 0 | 0 | 6 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 0.500 | 1.000 | 0.667 |
| CAT_DOCS_BASE | 4 | 0.500 | 0.750 | 0.600 |
| CAT_DEVIS | 5 | 0.714 | 1.000 | 0.833 |
| CAT_FACTURE | 3 | 0.750 | 1.000 | 0.857 |
| CAT_FORFAIT_QUITTANCE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RAPPORT_PUBLICATION | 7 | 1.000 | 0.143 | 0.250 |
| CAT_RECTIFICATION_GARANTIE | 3 | 0.333 | 0.333 | 0.333 |
| CAT_RECLAMATION_ESCALADE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_RELANCE_SUIVI | 5 | 1.000 | 0.600 | 0.750 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 0.500 | 0.667 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 1 | 0.333 | 1.000 | 0.500 |
| CAT_REFORME_ECONOMIQUE | 2 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 4 | 0.429 | 0.750 | 0.545 |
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

### Invalid or missing classifications

None in scheduled cases.

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 40; valid 40; status counts `{"security_bypass": 1, "valid": 39}`.
Conditional valid-only category micro-F1 0.830, primary accuracy 0.949, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 6/2/0; precision/recall/F1 0.750/1.000/0.857; false urgent alerts 2.
Action three-state accuracy 0.950; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [8.497651999990921]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 3.971/3.841/5.488 s; server generation total 147.882 s; prompt/generation tokens 30293/4011; generation rate 27.123 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 6 | 0 | 0 | 0 | 0 |
| P2 | 2 | 12 | 3 | 1 | 0 |
| P3 | 0 | 2 | 8 | 0 | 0 |
| P4 | 0 | 0 | 1 | 5 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 4 | 0.750 | 0.750 | 0.750 |
| CAT_DEVIS | 5 | 1.000 | 1.000 | 1.000 |
| CAT_FACTURE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 7 | 1.000 | 0.286 | 0.444 |
| CAT_RECTIFICATION_GARANTIE | 3 | 1.000 | 0.333 | 0.500 |
| CAT_RECLAMATION_ESCALADE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 5 | 1.000 | 0.600 | 0.750 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.500 | 1.000 | 0.667 |
| CAT_JUDICIAIRE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_AUTO_SYSTEME | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 4 | 0.667 | 0.500 | 0.571 |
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

### Invalid or missing classifications

None in scheduled cases.

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 40; valid 40; status counts `{"security_bypass": 1, "valid": 39}`.
Conditional valid-only category micro-F1 0.681, primary accuracy 0.769, P1 recall 0.833. These exclude rejected predictions.
End-to-end critical under-prioritization 1; P1 raw misses 4; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 5/0/1; precision/recall/F1 1.000/0.833/0.909; false urgent alerts 0.
Action three-state accuracy 0.350; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [7.973998599976767]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 2.799/2.602/4.611 s; server generation total 101.917 s; prompt/generation tokens 28410/3388; generation rate 33.243 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 5 | 0 | 1 | 0 | 0 |
| P2 | 0 | 1 | 8 | 9 | 0 |
| P3 | 0 | 0 | 1 | 9 | 0 |
| P4 | 0 | 0 | 0 | 6 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 0.429 | 1.000 | 0.600 |
| CAT_DOCS_BASE | 4 | 0.500 | 0.750 | 0.600 |
| CAT_DEVIS | 5 | 0.833 | 1.000 | 0.909 |
| CAT_FACTURE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 7 | 1.000 | 0.143 | 0.250 |
| CAT_RECTIFICATION_GARANTIE | 3 | 1.000 | 0.333 | 0.500 |
| CAT_RECLAMATION_ESCALADE | 3 | 1.000 | 0.667 | 0.800 |
| CAT_RELANCE_SUIVI | 5 | 1.000 | 0.600 | 0.750 |
| CAT_REPORTING_PILOTAGE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_COMPTA_HONORAIRES | 2 | 1.000 | 1.000 | 1.000 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_REFORME_ECONOMIQUE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 2 | 1.000 | 0.500 | 0.667 |
| CAT_INFO_SUIVI | 4 | 0.000 | 0.000 | 0.000 |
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

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
