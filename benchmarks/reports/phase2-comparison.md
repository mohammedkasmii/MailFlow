# MailFlow Phase 2 controlled smoke comparison

Dataset SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`. Model digests match: True. Generation settings match: True.
The baseline is historical and not a strictly controlled simultaneous comparison. No frozen test case was used for prompt development.

## Results

| Condition | Model | Coverage | Invalid rate | Category micro/macro F1 | Priority acc | P1 recall | Raw P1 misses | Invalid P1 | P1 fallback | False urgent | Review queue | Ref type errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline_historical | qwen2.5:7b | 1.000 | 0.000 | 0.500/0.500 | 0.333 | 0.000 | 1 | 0 | 0 | 0.000 | 1.000 | 3 |
| baseline_historical | qwen2.5:14b | 1.000 | 0.000 | 0.857/0.750 | 0.333 | 0.000 | 1 | 0 | 0 | 0.000 | 0.000 | 1 |
| baseline_historical | mistral-nemo:latest | 0.000 | 1.000 | 0.000/0.000 | 0.000 | 0.000 | 1 | 1 | 0 | 0.000 | 1.000 | 1 |
| enhanced_prompt_generate | qwen2.5:7b | 1.000 | 0.000 | 1.000/1.000 | 0.000 | 0.000 | 1 | 0 | 0 | 0.500 | 0.000 | 2 |
| enhanced_prompt_generate | qwen2.5:14b | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 1.000 | 0 | 0 | 0 | 0.000 | 0.333 | 1 |
| enhanced_prompt_generate | mistral-nemo:latest | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 0.000 | 1 | 0 | 0 | 0.000 | 0.000 | 0 |
| simplified_schema_generate | qwen2.5:7b | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 1.000 | 0 | 0 | 0 | 0.500 | 0.667 | 0 |
| simplified_schema_generate | qwen2.5:14b | 1.000 | 0.000 | 1.000/1.000 | 0.667 | 1.000 | 0 | 0 | 0 | 0.000 | 0.000 | 0 |
| simplified_schema_generate | mistral-nemo:latest | 1.000 | 0.000 | 1.000/1.000 | 0.000 | 0.000 | 1 | 0 | 0 | 0.000 | 0.000 | 0 |
| hybrid_generate | qwen2.5:7b | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 1.000 | 0 | 0 | 0 | 0.500 | 0.667 | 0 |
| hybrid_generate | qwen2.5:14b | 1.000 | 0.000 | 1.000/1.000 | 0.667 | 1.000 | 0 | 0 | 0 | 0.000 | 0.000 | 0 |
| hybrid_generate | mistral-nemo:latest | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 1.000 | 1 | 0 | 0 | 0.000 | 0.000 | 0 |
| enhanced_prompt_chat | qwen2.5:7b | 1.000 | 0.000 | 1.000/1.000 | 0.667 | 1.000 | 0 | 0 | 0 | 0.000 | 0.333 | 2 |
| enhanced_prompt_chat | qwen2.5:14b | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 1.000 | 0 | 0 | 0 | 0.000 | 0.000 | 1 |
| enhanced_prompt_chat | mistral-nemo:latest | 1.000 | 0.000 | 1.000/1.000 | 0.333 | 0.000 | 1 | 0 | 0 | 0.000 | 0.000 | 0 |

## Per-model failure analysis

### qwen2.5:7b

- baseline_historical: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 action True→None, DEV-001 review False→True, DEV-009 priority P1→P2, DEV-009 categories ['CAT_DEVIS', 'CAT_RELANCE_SUIVI']→['CAT_RECLAMATION_ESCALADE', 'CAT_INCIDENT_MESSAGERIE'], DEV-009 review False→True, DEV-018 priority P2→P3, DEV-018 action True→None.
- enhanced_prompt_generate: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 priority P3→P1, DEV-009 priority P1→P2, DEV-018 priority P2→P3, DEV-018 action True→False, DEV-018 review True→False.
- simplified_schema_generate: rejected none; P1 case raw P1 → final P1; rules none; mismatches DEV-001 priority P3→P1, DEV-001 review False→True, DEV-009 review False→True, DEV-018 priority P2→P3, DEV-018 action True→False, DEV-018 review True→False.
- hybrid_generate: rejected none; P1 case raw P1 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE; mismatches DEV-001 priority P3→P1, DEV-001 review False→True, DEV-009 review False→True, DEV-018 priority P2→P3, DEV-018 action True→False, DEV-018 review True→False.
- enhanced_prompt_chat: rejected none; P1 case raw P1 → final P1; rules none; mismatches DEV-009 review False→True, DEV-018 priority P2→P3, DEV-018 review True→False.

### qwen2.5:14b

- baseline_historical: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 priority P3→P2, DEV-009 priority P1→P2, DEV-009 categories ['CAT_DEVIS', 'CAT_RELANCE_SUIVI']→['CAT_DEVIS'], DEV-018 review True→False.
- enhanced_prompt_generate: rejected none; P1 case raw P1 → final P1; rules none; mismatches DEV-001 priority P3→P2, DEV-009 review False→True, DEV-018 priority P2→P3, DEV-018 review True→False.
- simplified_schema_generate: rejected none; P1 case raw P1 → final P1; rules none; mismatches DEV-001 priority P3→P2, DEV-018 review True→False.
- hybrid_generate: rejected none; P1 case raw P1 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE; mismatches DEV-001 priority P3→P2, DEV-018 review True→False.
- enhanced_prompt_chat: rejected none; P1 case raw P1 → final P1; rules none; mismatches DEV-001 priority P3→P2, DEV-018 priority P2→P3, DEV-018 review True→False.

### mistral-nemo:latest

- baseline_historical: rejected DEV-001 schema_violation, DEV-009 schema_violation, DEV-018 schema_violation; P1 case raw P2 → final no automatic classification; rules none; mismatches none.
- enhanced_prompt_generate: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 action True→False, DEV-009 priority P1→P2, DEV-018 priority P2→P4, DEV-018 action True→False, DEV-018 review True→False.
- simplified_schema_generate: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 priority P3→P4, DEV-001 action True→False, DEV-009 priority P1→P2, DEV-018 priority P2→P4, DEV-018 action True→False, DEV-018 review True→False.
- hybrid_generate: rejected none; P1 case raw P2 → final P1; rules GUARD_BLOCKAGE_IMMEDIATE, GUARD_REPEAT_CONSEQUENCE; mismatches DEV-001 priority P3→P4, DEV-001 action True→False, DEV-018 priority P2→P4, DEV-018 action True→False, DEV-018 review True→False.
- enhanced_prompt_chat: rejected none; P1 case raw P2 → final P2; rules none; mismatches DEV-001 action True→False, DEV-009 priority P1→P2, DEV-018 priority P2→P4, DEV-018 action True→False, DEV-018 review True→False.

## Candidate reference extraction

On 2 provisional synthetic challenge cases: precision 1.000, recall 1.000, F1 1.000 (7 TP, 0 FP, 0 FN). This does not validate production formats.

## Conditions and limitations

- baseline_historical: variant `baseline`, transport `generate`, prompt `f113d4fa3321023820868bd369c9bea035d8542f776b474595a8fee97dd8aa94`, schema `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`, rules `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`.
- enhanced_prompt_generate: variant `enhanced_prompt`, transport `generate`, prompt `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`, schema `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`, rules `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`.
- simplified_schema_generate: variant `simplified_schema`, transport `generate`, prompt `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`, schema `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`, rules `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`.
- hybrid_generate: variant `hybrid`, transport `generate`, prompt `cf05fabb0aa7ee447292126f75ba5ae88e493a9369751f882bce305993499697`, schema `10c796670746760f975833f8da41f8cf46b695db7963043f01f874baa64b4e4c`, rules `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`.
- enhanced_prompt_chat: variant `enhanced_prompt`, transport `chat`, prompt `2f8eac7b6ca75aac441dc2b8d22e18846067d671cb2f92d6d7d4fb54ba97fe41`, schema `7a41d61d44c8280d92d4d51b4206d110fc60518464461e379c4a97e6d016cc30`, rules `b4e2e19b867d8d17a7bf84188106fc36869c1dad9fc7b6bace1eb7964a975ed5`.

- Only three synthetic development cases per model, including one P1.
- Historical baseline shares digests and settings but was run earlier; model residency and production load were not controlled.
- Chat is a separate transport condition; differences on three examples cannot establish a transport effect.
- Reference extraction annotations cover two synthetic challenge cases only.
- No production model is selected.
