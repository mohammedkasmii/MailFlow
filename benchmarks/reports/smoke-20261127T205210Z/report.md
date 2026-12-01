# MailFlow synthetic Ollama benchmark

Mode: smoke | Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72` | Prompt SHA-256: `f113d4fa3321023820868bd369c9bea035d8542f776b474595a8fee97dd8aa94` | Schema SHA-256: `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`

All annotations are synthetic and provisional. These results do not establish production accuracy.

## Model comparison

| Model | Status | Valid / total | Micro-F1 | Macro-F1 | P1 recall | Unscored P1 | Critical misses | P95 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:7b | completed | 3/3 | 0.500 | 0.500 | 0.000 | 0 | 1 | 5.988 |
| qwen2.5:14b | completed | 3/3 | 0.857 | 0.750 | 0.000 | 0 | 1 | 10.091 |
| mistral-nemo:latest | completed | 0/3 | n/a | n/a | n/a | 1 | 0 | 6.831 |
| llama3.1:8b | completed | 2/3 | 1.000 | 1.000 | n/a | 1 | 0 | 4.765 |
| mistral:7b | completed | 2/3 | 1.000 | 1.000 | n/a | 1 | 0 | 6.187 |

## qwen2.5:7b

Primary accuracy: 0.667; priority accuracy: 0.333; action accuracy: 0.333 (3 known); review F1: 0.500.
P1 cases: 1; unscored P1 cases: 0; P1 precision: n/a.
Invalid JSON rate: 0.000; schema violation rate: 0.000; unsupported references: 0.
Cold start: 7.213 s; warm latency average/median/P95: 5.519/5.600/5.988 s; generation rate: 47.046 tokens/s; prompt/generation tokens: 2031/760.

### Priority confusion (actual rows, predicted columns)

| Actual | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| P1 | 0 | 1 | 0 | 0 |
| P2 | 0 | 0 | 1 | 0 |
| P3 | 0 | 0 | 1 | 0 |
| P4 | 0 | 0 | 0 | 0 |

### Per-category performance

| Category | Support scored/total | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_DEVIS | 1/1 | 0.000 | 0.000 | 0.000 |
| CAT_FACTURE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RAPPORT_PUBLICATION | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECTIFICATION_GARANTIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECLAMATION_ESCALADE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RELANCE_SUIVI | 1/1 | 0.000 | 0.000 | 0.000 |
| CAT_REPORTING_PILOTAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_COMPTA_HONORAIRES | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INCIDENT_MESSAGERIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_A_QUALIFIER | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_REFORME_ECONOMIQUE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INFO_SUIVI | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_ADMIN_INTERNE | 0/0 | 0.000 | 0.000 | 0.000 |

### Critical mistakes

- DEV-009: P1 → P2

### Failed or invalid responses

None observed.

## qwen2.5:14b

Primary accuracy: 1.000; priority accuracy: 0.333; action accuracy: 1.000 (3 known); review F1: 0.000.
P1 cases: 1; unscored P1 cases: 0; P1 precision: n/a.
Invalid JSON rate: 0.000; schema violation rate: 0.000; unsupported references: 0.
Cold start: 20.303 s; warm latency average/median/P95: 8.944/8.708/10.091 s; generation rate: 27.220 tokens/s; prompt/generation tokens: 2031/715.

### Priority confusion (actual rows, predicted columns)

| Actual | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| P1 | 0 | 1 | 0 | 0 |
| P2 | 0 | 1 | 0 | 0 |
| P3 | 0 | 1 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 |

### Per-category performance

| Category | Support scored/total | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_DEVIS | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_FACTURE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RAPPORT_PUBLICATION | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECTIFICATION_GARANTIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECLAMATION_ESCALADE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RELANCE_SUIVI | 1/1 | 0.000 | 0.000 | 0.000 |
| CAT_REPORTING_PILOTAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_COMPTA_HONORAIRES | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INCIDENT_MESSAGERIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_A_QUALIFIER | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_REFORME_ECONOMIQUE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INFO_SUIVI | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_ADMIN_INTERNE | 0/0 | 0.000 | 0.000 | 0.000 |

### Critical mistakes

- DEV-009: P1 → P2

### Failed or invalid responses

None observed.

## mistral-nemo:latest

Primary accuracy: n/a; priority accuracy: n/a; action accuracy: n/a (0 known); review F1: n/a.
P1 cases: 1; unscored P1 cases: 1; P1 precision: n/a.
Invalid JSON rate: 0.000; schema violation rate: 1.000; unsupported references: 0.
Cold start: 17.512 s; warm latency average/median/P95: 6.210/6.408/6.831 s; generation rate: 33.601 tokens/s; prompt/generation tokens: 1925/608.

### Priority confusion (actual rows, predicted columns)

| Actual | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 0 | 0 | 0 |
| P3 | 0 | 0 | 0 | 0 |
| P4 | 0 | 0 | 0 | 0 |

### Per-category performance

| Category | Support scored/total | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 0/1 | n/a | n/a | n/a |
| CAT_DOCS_BASE | 0/0 | n/a | n/a | n/a |
| CAT_DEVIS | 0/1 | n/a | n/a | n/a |
| CAT_FACTURE | 0/0 | n/a | n/a | n/a |
| CAT_FORFAIT_QUITTANCE | 0/1 | n/a | n/a | n/a |
| CAT_CONTRADICTOIRE_ARBITRAGE | 0/0 | n/a | n/a | n/a |
| CAT_RAPPORT_PUBLICATION | 0/0 | n/a | n/a | n/a |
| CAT_RECTIFICATION_GARANTIE | 0/0 | n/a | n/a | n/a |
| CAT_RECLAMATION_ESCALADE | 0/0 | n/a | n/a | n/a |
| CAT_RELANCE_SUIVI | 0/1 | n/a | n/a | n/a |
| CAT_REPORTING_PILOTAGE | 0/0 | n/a | n/a | n/a |
| CAT_COMPTA_HONORAIRES | 0/0 | n/a | n/a | n/a |
| CAT_INCIDENT_MESSAGERIE | 0/0 | n/a | n/a | n/a |
| CAT_A_QUALIFIER | 0/0 | n/a | n/a | n/a |
| CAT_JUDICIAIRE | 0/0 | n/a | n/a | n/a |
| CAT_REFORME_ECONOMIQUE | 0/0 | n/a | n/a | n/a |
| CAT_AUTO_SYSTEME | 0/0 | n/a | n/a | n/a |
| CAT_INFO_SUIVI | 0/0 | n/a | n/a | n/a |
| CAT_ADMIN_INTERNE | 0/0 | n/a | n/a | n/a |

### Critical mistakes

None observed in valid predictions.

### Failed or invalid responses

- DEV-001: schema_violation — 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...01', 'source': 'body'}]
- DEV-009: schema_violation — 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []
- DEV-018: schema_violation — 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []

## llama3.1:8b

Primary accuracy: 1.000; priority accuracy: 0.500; action accuracy: 1.000 (2 known); review F1: 0.000.
P1 cases: 1; unscored P1 cases: 1; P1 precision: n/a.
Invalid JSON rate: 0.000; schema violation rate: 0.333; unsupported references: 0.
Cold start: 10.257 s; warm latency average/median/P95: 4.179/4.024/4.765 s; generation rate: 45.067 tokens/s; prompt/generation tokens: 1975/545.

### Priority confusion (actual rows, predicted columns)

| Actual | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 0 | 1 | 0 |
| P3 | 0 | 0 | 1 | 0 |
| P4 | 0 | 0 | 0 | 0 |

### Per-category performance

| Category | Support scored/total | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_DEVIS | 0/1 | 0.000 | 0.000 | 0.000 |
| CAT_FACTURE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RAPPORT_PUBLICATION | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECTIFICATION_GARANTIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECLAMATION_ESCALADE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RELANCE_SUIVI | 0/1 | 0.000 | 0.000 | 0.000 |
| CAT_REPORTING_PILOTAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_COMPTA_HONORAIRES | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INCIDENT_MESSAGERIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_A_QUALIFIER | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_REFORME_ECONOMIQUE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INFO_SUIVI | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_ADMIN_INTERNE | 0/0 | 0.000 | 0.000 | 0.000 |

### Critical mistakes

None observed in valid predictions.

### Failed or invalid responses

- DEV-009: schema_violation — 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]

## mistral:7b

Primary accuracy: 1.000; priority accuracy: 0.500; action accuracy: 1.000 (2 known); review F1: 0.667.
P1 cases: 1; unscored P1 cases: 1; P1 precision: n/a.
Invalid JSON rate: 0.000; schema violation rate: 0.333; unsupported references: 0.
Cold start: 17.639 s; warm latency average/median/P95: 6.108/6.073/6.187 s; generation rate: 54.865 tokens/s; prompt/generation tokens: 2486/981.

### Priority confusion (actual rows, predicted columns)

| Actual | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| P1 | 0 | 0 | 0 | 0 |
| P2 | 0 | 0 | 1 | 0 |
| P3 | 0 | 0 | 1 | 0 |
| P4 | 0 | 0 | 0 | 0 |

### Per-category performance

| Category | Support scored/total | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CAT_MISSION_EXPERTISE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_DOCS_BASE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_DEVIS | 0/1 | 0.000 | 0.000 | 0.000 |
| CAT_FACTURE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_FORFAIT_QUITTANCE | 1/1 | 1.000 | 1.000 | 1.000 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RAPPORT_PUBLICATION | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECTIFICATION_GARANTIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RECLAMATION_ESCALADE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_RELANCE_SUIVI | 0/1 | 0.000 | 0.000 | 0.000 |
| CAT_REPORTING_PILOTAGE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_COMPTA_HONORAIRES | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INCIDENT_MESSAGERIE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_A_QUALIFIER | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_JUDICIAIRE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_REFORME_ECONOMIQUE | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_AUTO_SYSTEME | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_INFO_SUIVI | 0/0 | 0.000 | 0.000 | 0.000 |
| CAT_ADMIN_INTERNE | 0/0 | 0.000 | 0.000 | 0.000 |

### Critical mistakes

None observed in valid predictions.

### Failed or invalid responses

- DEV-009: schema_violation — 1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]

## Representative disagreements

- DEV-001: qwen2.5:7b: P3, CAT_MISSION_EXPERTISE; qwen2.5:14b: P2, CAT_MISSION_EXPERTISE; llama3.1:8b: P3, CAT_MISSION_EXPERTISE; mistral:7b: P3, CAT_MISSION_EXPERTISE
- DEV-009: qwen2.5:7b: P2, CAT_RECLAMATION_ESCALADE; qwen2.5:14b: P2, CAT_DEVIS
- DEV-018: qwen2.5:7b: P3, CAT_FORFAIT_QUITTANCE; qwen2.5:14b: P2, CAT_FORFAIT_QUITTANCE; llama3.1:8b: P3, CAT_FORFAIT_QUITTANCE; mistral:7b: P3, CAT_FORFAIT_QUITTANCE

## Candidates for further evaluation

qwen2.5:14b, qwen2.5:7b

## Limitations

- Synthetic, provisional labels; no independently validated production accuracy.
- Small P1 and rare-category support; results must not set production thresholds.
- GPU telemetry unavailable over the Ollama API.
