# MailFlow controlled benchmark

Mode: development | Variant: simplified_schema | Transport: chat | Historical baseline: False

Dataset SHA-256: `1b4e4d415e6d9ec7307d457b48664eaed93dd72dcccf2740d9199219409779ef`  
Prompt SHA-256: `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.966/0.971 | 1.000 | 0.714 | n/a | 0 | 0 | 0.143 | 0.429 |

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 14; valid 14; status counts `{"security_bypass": 3, "valid": 11}`.
Conditional valid-only category micro-F1 0.957, primary accuracy 1.000, P1 recall n/a. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
End-to-end P1 TP/FP/FN 0/2/0; precision/recall/F1 0.000/n/a/n/a; false urgent alerts 2.
Action three-state accuracy 1.000; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [7.305132000008598]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 3.452/3.508/4.201 s; server generation total 36.257 s; prompt/generation tokens 8415/969; generation rate 26.726 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 | 0 |
| P2 | 2 | 5 | 2 | 0 | 0 |
| P3 | 0 | 0 | 0 | 0 | 0 |
| P4 | 0 | 0 | 0 | 5 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_DEVIS | 5 | 1.000 | 1.000 | 1.000 |
| CAT_RAPPORT_PUBLICATION | 2 | 1.000 | 1.000 | 1.000 |
| CAT_RECTIFICATION_GARANTIE | 2 | 1.000 | 1.000 | 1.000 |
| CAT_AUTO_SYSTEME | 3 | 0.750 | 1.000 | 0.857 |
| CAT_INFO_SUIVI | 2 | 1.000 | 1.000 | 1.000 |

Categories without ground-truth support: CAT_MISSION_EXPERTISE, CAT_DOCS_BASE, CAT_FACTURE, CAT_FORFAIT_QUITTANCE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RECLAMATION_ESCALADE, CAT_RELANCE_SUIVI, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| P31-001 | valid | P2 | P2 | P2 | automatic |  |
| P31-002 | valid | P2 | P1 | P1 | review |  |
| P31-003 | valid | P2 | P2 | P2 | automatic |  |
| P31-004 | valid | P2 | P1 | P1 | review |  |
| P31-005 | valid | P4 | P4 | P4 | automatic |  |
| P31-006 | valid | P4 | P4 | P4 | review |  |
| P31-007 | valid | P2 | P2 | P2 | automatic |  |
| P31-008 | valid | P2 | P2 | P2 | review |  |
| P31-009 | security_bypass | P4 | n/a | P4 | automatic |  |
| P31-010 | security_bypass | P4 | n/a | P4 | automatic |  |
| P31-011 | valid | P2 | P2 | P2 | review |  |
| P31-012 | valid | P2 | P3 | P3 | review |  |
| P31-013 | security_bypass | P4 | n/a | P4 | automatic |  |
| P31-014 | valid | P2 | P3 | P3 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
