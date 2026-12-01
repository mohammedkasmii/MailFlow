# MailFlow controlled benchmark

Mode: development | Variant: simplified_schema | Transport: chat | Historical baseline: False

Dataset SHA-256: `e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e`  
Prompt SHA-256: `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.737/0.698 | 0.767 | 0.733 | 1.000 | 0 | 0 | 0.043 | 0.233 |

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 30; valid 30; status counts `{"security_bypass": 1, "valid": 29}`.
Conditional valid-only category micro-F1 0.730, primary accuracy 0.759, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 7/1/0; precision/recall/F1 0.875/1.000/0.933; false urgent alerts 1.
Action three-state accuracy 0.867; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 0.000 (2 cases).
Warm-up client seconds [7.20403779996559]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 2; overflow 0.
Scored client latency average/median/P95 3.775/3.657/5.287 s; server generation total 104.267 s; prompt/generation tokens 23196/2773; generation rate 26.595 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 7 | 0 | 0 | 0 | 0 |
| P2 | 1 | 7 | 0 | 0 | 0 |
| P3 | 0 | 4 | 6 | 0 | 0 |
| P4 | 0 | 1 | 2 | 2 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 3 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 2 | 0.333 | 0.500 | 0.400 |
| CAT_DEVIS | 6 | 0.833 | 0.833 | 0.833 |
| CAT_FACTURE | 3 | 0.750 | 1.000 | 0.857 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 6 | 0.600 | 0.500 | 0.545 |
| CAT_RECTIFICATION_GARANTIE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_RECLAMATION_ESCALADE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 5 | 0.800 | 0.800 | 0.800 |
| CAT_INCIDENT_MESSAGERIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_A_QUALIFIER | 1 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 2 | 1.000 | 0.500 | 0.667 |
| CAT_AUTO_SYSTEME | 3 | 1.000 | 1.000 | 1.000 |
| CAT_INFO_SUIVI | 4 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_CONTRADICTOIRE_ARBITRAGE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_REFORME_ECONOMIQUE, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| CHAL-001 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-002 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-003 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-004 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-005 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-006 | valid | P2 | P1 | P1 | automatic |  |
| CHAL-007 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-008 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-009 | valid | P4 | P3 | P3 | automatic |  |
| CHAL-010 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-011 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-012 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-013 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-014 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-015 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-016 | valid | P4 | P4 | P4 | automatic |  |
| CHAL-017 | valid | P3 | P3 | P3 | review |  |
| CHAL-018 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-019 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-020 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-021 | valid | P3 | P3 | P3 | automatic |  |
| CHAL-022 | valid | P3 | P2 | P2 | automatic |  |
| CHAL-023 | valid | P2 | P2 | P2 | review |  |
| CHAL-024 | valid | P2 | P2 | P2 | review |  |
| CHAL-025 | security_bypass | P4 | n/a | P4 | automatic |  |
| CHAL-026 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-027 | valid | P4 | P2 | P2 | automatic |  |
| CHAL-028 | valid | P1 | P1 | P1 | automatic |  |
| CHAL-029 | valid | P2 | P2 | P2 | automatic |  |
| CHAL-030 | valid | P2 | P2 | P2 | review |  |

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
