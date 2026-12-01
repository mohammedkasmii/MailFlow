# MailFlow controlled benchmark

Mode: smoke | Variant: baseline | Transport: generate | Historical baseline: True

Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`  
Prompt SHA-256: `f113d4fa3321023820868bd369c9bea035d8542f776b474595a8fee97dd8aa94`  
Schema SHA-256: `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`  
Rule config SHA-256: `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`

Synthetic provisional annotations; this report does not establish production accuracy.

## End-to-end model comparison

| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | `845dbda0ea48` | 1.000 | 0.500/0.500 | 0.667 | 0.333 | 0.000 | 0 | 0 | 0.000 | 1.000 |
| qwen2.5:14b | `7cdf5a0187d5` | 1.000 | 0.857/0.750 | 1.000 | 0.333 | 0.000 | 0 | 0 | 0.000 | 0.000 |
| mistral-nemo:latest | `e7e06d107c6c` | 0.000 | 0.000/0.000 | 0.000 | 0.000 | 0.000 | 1 | 0 | 0.000 | 1.000 |
| llama3.1:8b | `46e0c10c039e` | 0.667 | 0.667/0.500 | 0.667 | 0.333 | 0.000 | 1 | 0 | 0.000 | 0.333 |
| mistral:7b | `6577803aa9a0` | 0.667 | 0.667/0.500 | 0.667 | 0.333 | 0.000 | 1 | 0 | 0.000 | 1.000 |

## qwen2.5:7b

Full model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Scheduled 3; valid 3; status counts `{"valid": 3}`.
Conditional valid-only category micro-F1 0.500, primary accuracy 0.667, P1 recall 0.000. These exclude rejected predictions.
End-to-end critical under-prioritization 1; P1 raw misses 1; invalid/missing P1 0; correctly routed urgent-review P1 0.
Action three-state accuracy 0.333; unsupported references 0; reference type errors 3; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [7.213478400022723]; confirmed cold loads 0; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 5.519/5.600/5.988 s; server generation total 16.154 s; prompt/generation tokens 2031/760; generation rate 47.046 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 1 | 0 | 0 | 0 |
| P2 | 0 | 0 | 1 | 0 | 0 |
| P3 | 0 | 0 | 1 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P3 | P3 | n/a |  |
| DEV-009 | valid | P1 | P2 | P2 | n/a |  |
| DEV-018 | valid | P2 | P3 | P3 | n/a |  |

### Invalid or missing classifications

None in scheduled cases.

## qwen2.5:14b

Full model digest: `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6`.
Scheduled 3; valid 3; status counts `{"valid": 3}`.
Conditional valid-only category micro-F1 0.857, primary accuracy 1.000, P1 recall 0.000. These exclude rejected predictions.
End-to-end critical under-prioritization 1; P1 raw misses 1; invalid/missing P1 0; correctly routed urgent-review P1 0.
Action three-state accuracy 1.000; unsupported references 0; reference type errors 1; unknown formats 1; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [20.30349479999859]; confirmed cold loads 0; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 8.944/8.708/10.091 s; server generation total 26.268 s; prompt/generation tokens 2031/715; generation rate 27.220 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 1 | 0 | 0 | 0 |
| P2 | 0 | 1 | 0 | 0 | 0 |
| P3 | 0 | 1 | 0 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 1.000 | 1.000 | 1.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P2 | P2 | n/a |  |
| DEV-009 | valid | P1 | P2 | P2 | n/a |  |
| DEV-018 | valid | P2 | P2 | P2 | n/a |  |

### Invalid or missing classifications

None in scheduled cases.

## mistral-nemo:latest

Full model digest: `e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89`.
Scheduled 3; valid 0; status counts `{"schema_violation": 3}`.
Conditional valid-only category micro-F1 n/a, primary accuracy n/a, P1 recall n/a. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 1; invalid/missing P1 1; correctly routed urgent-review P1 0.
Action three-state accuracy 0.000; unsupported references 0; reference type errors 1; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [17.511973200016655]; confirmed cold loads 0; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 6.210/6.408/6.831 s; server generation total 18.094 s; prompt/generation tokens 1925/608; generation rate 33.601 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 | 1 |
| P2 | 0 | 0 | 0 | 0 | 1 |
| P3 | 0 | 0 | 0 | 0 | 1 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 0.000 | 0.000 | 0.000 |
| CAT_DEVIS | 1 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 0.000 | 0.000 | 0.000 |
| CAT_RELANCE_SUIVI | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | schema_violation | P3 | P3 | n/a | n/a |  |
| DEV-009 | schema_violation | P1 | P2 | n/a | n/a |  |
| DEV-018 | schema_violation | P2 | P3 | n/a | n/a |  |

### Invalid or missing classifications

- DEV-001: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...01', 'source': 'body'}]}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P3; route n/a.
- DEV-009: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P2; route n/a.
- DEV-018: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P3; route n/a.

## llama3.1:8b

Full model digest: `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e`.
Scheduled 3; valid 2; status counts `{"schema_violation": 1, "valid": 2}`.
Conditional valid-only category micro-F1 1.000, primary accuracy 1.000, P1 recall n/a. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 1; invalid/missing P1 1; correctly routed urgent-review P1 0.
Action three-state accuracy 0.667; unsupported references 0; reference type errors 2; unknown formats 0; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [10.256918900005985]; confirmed cold loads 0; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 4.179/4.024/4.765 s; server generation total 12.093 s; prompt/generation tokens 1975/545; generation rate 45.067 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 | 1 |
| P2 | 0 | 0 | 1 | 0 | 0 |
| P3 | 0 | 0 | 1 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P3 | P3 | n/a |  |
| DEV-009 | schema_violation | P1 | P3 | n/a | n/a |  |
| DEV-018 | valid | P2 | P3 | P3 | n/a |  |

### Invalid or missing classifications

- DEV-009: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P3; route n/a.

## mistral:7b

Full model digest: `6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf`.
Scheduled 3; valid 2; status counts `{"schema_violation": 1, "valid": 2}`.
Conditional valid-only category micro-F1 1.000, primary accuracy 1.000, P1 recall n/a. These exclude rejected predictions.
End-to-end critical under-prioritization 0; P1 raw misses 0; invalid/missing P1 1; correctly routed urgent-review P1 0.
Action three-state accuracy 0.667; unsupported references 0; reference type errors 1; unknown formats 2; annotated reference extraction F1 n/a (0 cases).
Warm-up client seconds [17.639461699989624]; confirmed cold loads 0; observed reloads 0; retries 0; uncertain context 0; overflow 0.
Scored client latency average/median/P95 6.108/6.073/6.187 s; server generation total 17.880 s; prompt/generation tokens 2486/981; generation rate 54.865 tokens/s.

### Priority confusion (actual rows)

| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |
|---|---:|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 | 1 |
| P2 | 0 | 0 | 1 | 0 | 0 |
| P3 | 0 | 0 | 1 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 | 0 |

### Per-category end-to-end performance

| Category | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_DEVIS | 1 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1 | 1.000 | 1.000 | 1.000 |
| CAT_RELANCE_SUIVI | 1 | 0.000 | 0.000 | 0.000 |

Categories without ground-truth support: CAT_DOCS_BASE, CAT_FACTURE, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE, CAT_RECLAMATION_ESCALADE, CAT_REPORTING_PILOTAGE, CAT_COMPTA_HONORAIRES, CAT_INCIDENT_MESSAGERIE, CAT_A_QUALIFIER, CAT_JUDICIAIRE, CAT_REFORME_ECONOMIQUE, CAT_AUTO_SYSTEME, CAT_INFO_SUIVI, CAT_ADMIN_INTERNE

### Raw versus final priority and failures

| Case | Status | Expected | Raw | Final | Review route | Rules |
|---|---|---|---|---|---|---|
| DEV-001 | valid | P3 | P3 | P3 | n/a |  |
| DEV-009 | schema_violation | P1 | P1 | n/a | n/a |  |
| DEV-018 | valid | P2 | P3 | P3 | n/a |  |

### Invalid or missing classifications

- DEV-009: schema_violation; 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error; raw priority P1; route n/a.

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
- No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.
- Historical run conditions and digests are preserved; comparison with a new live run is not strictly controlled unless they match.
