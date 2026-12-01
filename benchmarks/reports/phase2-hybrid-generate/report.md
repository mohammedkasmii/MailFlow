# MailFlow controlled benchmark

Mode: smoke | Variant: hybrid | Transport: generate | Historical baseline: False

Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`  
Prompt SHA-256: `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`  
Schema SHA-256: `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 1.000 | 1.000/1.000 | 1.000 | 0.333 | 1.000 | 0 | 0 | 0.500 | 0.667 |
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 1.000/1.000 | 1.000 | 0.667 | 1.000 | 0 | 0 | 0.000 | 0.000 |
| mistral-nemo:latest | `e7e06d107c6c` | 1.000 | 1.000/1.000 | 1.000 | 0.333 | 1.000 | 0 | 0 | 0.000 | 0.000 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 3; valid 3; status counts `{"valid": 3}`.
Conditional valid-only category micro-F1 1.000, primary accuracy 1.000, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
Action three-state accuracy 0.667; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [5.6520002000033855]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 2.818/2.607/3.660 s; server generation total 7.429 s; prompt/generation tokens 2346/346; generation rate 46.575 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 0 | 1 | 0 | 0 |
| P3 | 1 | 0 | 0 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 1.000 | 1.000 | 1.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P1 | P1 | automatic |  |
| DEV-009 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-018 | valid | P2 | P3 | P3 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 3; valid 3; status counts `{"valid": 3}`.
Conditional valid-only category micro-F1 1.000, primary accuracy 1.000, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 0; correctly routed urgent-review P1 0.
Action three-state accuracy 1.000; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [8.736385500000324]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 4.014/3.988/4.737 s; server generation total 11.153 s; prompt/generation tokens 2346/302; generation rate 27.079 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 1 | 0 | 0 | 0 |
| P3 | 0 | 1 | 0 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 1.000 | 1.000 | 1.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P2 | P2 | automatic |  |
| DEV-009 | valid | P1 | P1 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-018 | valid | P2 | P2 | P2 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 3; valid 3; status counts `{"valid": 3}`.
Conditional valid-only category micro-F1 1.000, primary accuracy 1.000, P1 recall 1.000. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 1; invalid/missing P1 0; correctly routed urgent-review P1 0.
Action three-state accuracy 0.333; unsupported references 0; reference type errors 0; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [8.114760099968407]; confirmed cold loads 1; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 2.918/2.885/3.032 s; server generation total 8.226 s; prompt/generation tokens 2204/274; generation rate 33.309 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 0 | 0 | 1 | 0 |
| P3 | 0 | 0 | 0 | 1 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 1.000 | 1.000 | 1.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P4 | P4 | automatic |  |
| DEV-009 | valid | P1 | P2 | P1 | automatic | GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE |
| DEV-018 | valid | P2 | P4 | P4 | automatic |  |

### Invalid or missing classifications

None in scheduled cases.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
