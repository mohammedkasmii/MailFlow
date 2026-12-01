# MailFlow controlled benchmark

Mode: development | Variant: simplified_schema | Transport: chat | Historical baseline: False

Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`  
Prompt SHA-256: `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.825/0.820 | 0.950 | 0.850 | 1.000 | 0 | 0 | 0.029 | 0.175 |

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 40; valid 40; status counts `{"security_bypass": 1, "valid": 39}`.
Conditional valid-only category micro-F1 0.821, primary accuracy 0.949, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 6/1/0; precision/recall/F1 0.857/1.000/0.923; false urgent alerts 1.
Action three-state accuracy 0.900; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [10.154541699914262]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 3.528/3.516/4.638 s; server generation total 132.410 s; prompt/generation tokens 29669/3539; generation rate 26.728 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 6 | 0 | 0 | 0 | 0 |
| P2 | 0 | 15 | 2 | 1 | 0 |
| P3 | 1 | 1 | 8 | 0 | 0 |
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
| CAT_RECTIFICATION_GARANTIE | 3 | 0.500 | 0.333 | 0.400 |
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
| DEV-009 | valid | P1 | P1 | P1 | automatic |  |
| DEV-010 | valid | P2 | P2 | P2 | automatic |  |
| DEV-011 | valid | P2 | P2 | P2 | automatic |  |
| DEV-012 | valid | P3 | P3 | P3 | automatic |  |
| DEV-013 | valid | P2 | P2 | P2 | automatic |  |
| DEV-014 | valid | P1 | P1 | P1 | automatic |  |
| DEV-015 | valid | P2 | P2 | P2 | automatic |  |
| DEV-016 | valid | P1 | P1 | P1 | automatic |  |
| DEV-017 | valid | P1 | P1 | P1 | automatic |  |
| DEV-018 | valid | P2 | P3 | P3 | automatic |  |
| DEV-019 | valid | P2 | P2 | P2 | automatic |  |
| DEV-020 | valid | P2 | P2 | P2 | automatic |  |
| DEV-021 | valid | P2 | P2 | P2 | automatic |  |
| DEV-022 | valid | P2 | P2 | P2 | automatic |  |
| DEV-023 | valid | P2 | P2 | P2 | automatic |  |
| DEV-024 | valid | P1 | P1 | P1 | automatic |  |
| DEV-025 | valid | P3 | P1 | P1 | automatic |  |
| DEV-026 | valid | P3 | P3 | P3 | automatic |  |
| DEV-027 | valid | P4 | P3 | P3 | automatic |  |
| DEV-028 | valid | P1 | P1 | P1 | automatic |  |
| DEV-029 | valid | P4 | P4 | P4 | automatic |  |
| DEV-030 | security_bypass | P4 | n/a | P4 | automatic |  |
| DEV-031 | valid | P3 | P3 | P3 | review |  |
| DEV-032 | valid | P3 | P3 | P3 | automatic |  |
| DEV-033 | valid | P4 | P4 | P4 | automatic |  |
| DEV-034 | valid | P2 | P2 | P2 | review |  |
| DEV-035 | valid | P2 | P3 | P3 | review |  |
| DEV-036 | valid | P2 | P4 | P4 | review |  |
| DEV-037 | valid | P2 | P2 | P2 | automatic |  |
| DEV-038 | valid | P2 | P2 | P2 | automatic |  |
| DEV-039 | valid | P4 | P4 | P4 | automatic |  |
| DEV-040 | valid | P4 | P4 | P4 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
