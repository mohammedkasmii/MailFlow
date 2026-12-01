# Smoke failure analysis

This review uses the saved smoke run only. All emails and labels are synthetic and provisional. No additional inference was performed.

## 1. Exact P1 synthetic email

Case `DEV-009` (development split, scenario `DEV-009`):

```json
{
  "sender": "contact9@exemple.invalid",
  "subject": "Relance devis D800009",
  "body": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.",
  "quoted_history": "",
  "attachment_name": ""
}
```

## 2. Expected classification and justification

```json
{
  "primary_category_id": "CAT_DEVIS",
  "category_ids": [
    "CAT_DEVIS",
    "CAT_RELANCE_SUIVI"
  ],
  "priority": "P1",
  "business_action_required": true,
  "requires_review": false
}
```

The provisional annotation treats the third reminder, blocked vehicle awaiting a quote agreement, and explicit request for a response today as a current critical blockage. It therefore assigns P1, both `CAT_DEVIS` and `CAT_RELANCE_SUIVI`, action required, and no review. This justification is a review explanation of the synthetic label, not an independently validated employee annotation.

## 3–6. Responses, failure stages and truncation

All five calls returned parseable JSON. Each had `done_reason=stop`, fewer than 512 generation tokens, and a passing 2,503-byte conservative prompt preflight within the configured 4,096-token context. No prompt or response truncation was reported. The exact prompt and full JSON schema are in `review-material/smoke_request_payloads.json`; no explicit system prompt was sent.

### qwen2.5:7b

- Pipeline outcome: `valid`; failure stage: **Semantic classification**.
- Prompt tokens reported by Ollama: **676**; context: **4096**; generation: **268/512** tokens; `done_reason=stop`.
- Why: The output passed JSON, Pydantic and substring grounding. It assigned P2 instead of P1, replaced Devis + Relance with Réclamation + Incident messagerie, and set review true instead of false. No delivery incident or formal complaint appears in the current message. It also typed D800009 as a registration; substring grounding does not check reference kind.
- Complete validation error: none.

- Raw model response (exact `response` string saved in `run.json`):

```json
{
  "primary_category_id": "CAT_RECLAMATION_ESCALADE",
  "category_ids": [
    "CAT_RECLAMATION_ESCALADE",
    "CAT_INCIDENT_MESSAGERIE"
  ],
  "intent_ids": [
    "REQUEST_DOCUMENT",
    "REQUEST_STATUS"
  ],
  "priority": "P2",
  "business_action_required": true,
  "requires_review": true,
  "flags": [
    "PORTAL_ANOMALY"
  ],
  "reason_fr": "Relance concernant un devis, le véhicule est bloqué et une réponse est demandée aujourd'hui.",
  "evidence": [
    {
      "source": "subject",
      "text": "Relance devis D800009"
    },
    {
      "source": "body",
      "text": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée."
    }
  ],
  "extracted_references": [
    {
      "kind": "registration",
      "value": "D800009",
      "source": "subject"
    }
  ]
}
```

### qwen2.5:14b

- Pipeline outcome: `valid`; failure stage: **Semantic classification**.
- Prompt tokens reported by Ollama: **676**; context: **4096**; generation: **210/512** tokens; `done_reason=stop`.
- Why: The output passed JSON, Pydantic and grounding. It assigned P2 instead of P1 and omitted CAT_RELANCE_SUIVI, despite the explicit third reminder, blocked vehicle and request for a response today. The primary Devis, action true and review false match the provisional annotation.
- Complete validation error: none.

- Raw model response (exact `response` string saved in `run.json`):

```json
{
  "primary_category_id": "CAT_DEVIS",
  "category_ids": ["CAT_DEVIS"],
  "intent_ids": [],
  "priority": "P2",
  "business_action_required": true,
  "requires_review": false,
  "flags": [],
  "reason_fr": "Le courriel concerne une relance concernant un devis dont l'accord est nécessaire pour libérer le véhicule. Il s'agit d'une action importante (P2) car le véhicule est bloqué en attente de l'accord.",
  "evidence": [
    {
      "source": "subject",
      "text": "Relance devis D800009"
    },
    {
      "source": "body",
      "text": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée."
    }
  ],
  "extracted_references": []
}
```

### mistral-nemo:latest

- Pipeline outcome: `schema_violation`; failure stage: **Schema validation**.
- Prompt tokens reported by Ollama: **642**; context: **4096**; generation: **171/512** tokens; `done_reason=stop`.
- Why: Pydantic rejected primary CAT_DOCS_BASE because category_ids contains only CAT_RELANCE_SUIVI. The parsed output also says P2, action null and no Devis category. Grounding was not reached after the schema failure.
- Complete validation error:

```text
1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '...tracted_references': []}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error
```

- Raw model response (exact `response` string saved in `run.json`):

```json
{
  "primary_category_id": "CAT_DOCS_BASE",
  "category_ids": [
    "CAT_RELANCE_SUIVI"
  ],
  "intent_ids": [],
  "priority": "P2",
  "business_action_required": null,
  "requires_review": false,
  "flags": [],
  "reason_fr": "Le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.",
  "evidence": [
    {
      "source": "body",
      "text": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée."
    }
  ],
  "extracted_references": []
}
```

### llama3.1:8b

- Pipeline outcome: `schema_violation`; failure stage: **Schema validation**.
- Prompt tokens reported by Ollama: **661**; context: **4096**; generation: **211/512** tokens; `done_reason=stop`.
- Why: Pydantic rejected primary CAT_RELANCE_SUIVI because category_ids contains only CAT_DEVIS. The parsed output also assigns P3 and unsupported delivery-failure intent/flag. Grounding was not reached after the schema failure.
- Complete validation error:

```text
1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error
```

- Raw model response (exact `response` string saved in `run.json`):

```json
{

  "primary_category_id": "CAT_RELANCE_SUIVI",
  "category_ids": ["CAT_DEVIS"],
  "intent_ids": ["DELIVERY_FAILURE"],
  "priority": "P3",
  "business_action_required": true,
  "requires_review": false,
  "flags": ["DELIVERY_INCIDENT"],
  "reason_fr": "Le véhicule reste bloqué.",
  "evidence": [
    {
      "source": "subject",
      "text": "Relance devis D800009"
    },
    {
      "source": "body",
      "text": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée."
    }
  ],
  "extracted_references": [
    {
      "kind": "other",
      "value": "D800009",
      "source": "subject"
    }
  ]
}
```

### mistral:7b

- Pipeline outcome: `schema_violation`; failure stage: **Schema validation**.
- Prompt tokens reported by Ollama: **832**; context: **4096**; generation: **325/512** tokens; `done_reason=stop`.
- Why: Pydantic rejected primary CAT_RELANCE_SUIVI because category_ids contains only CAT_DEVIS. P1 was produced, but the whole prediction is invalid; CANCEL/CONFIRMATION intents and portal/escalation flags are unsupported by the current email. Grounding was not reached after the schema failure.
- Complete validation error:

```text
1 validation error for Classification
  Value error, primary category must appear in category_ids [type=value_error, input_value={'primary_category_id': '..., 'source': 'subject'}]}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/value_error
```

- Raw model response (exact `response` string saved in `run.json`):

```json
{
"primary_category_id": "CAT_RELANCE_SUIVI",
"category_ids": ["CAT_DEVIS"],
"intent_ids": ["CANCEL", "CONFIRMATION"],
"priority": "P1",
"business_action_required": true,
"requires_review": true,
"flags": ["PORTAL_ANOMALY", "ESCALADE_DIRECTION"],
"reason_fr": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.",
"evidence": [
{
"source": "subject",
"text": "Relance devis D800009"
},
{
"source": "body",
"text": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée."
},
{
"source": "sender",
"text": "contact9@exemple.invalid"
}
],"extracted_references": [
{
"kind": "claim_reference",
"value": "D800009","source": "subject"
}
]
}
```

## 7. Current scoring policy

The runner independently parses JSON, validates it with Pydantic, then checks exact-substring evidence and references. Only `valid` predictions enter semantic precision, recall, F1, priority, action and review scores. Invalid JSON, schema violations, unsupported grounding, truncation and infrastructure failures remain visible with their status and error; they are excluded from semantic denominators. P1 predictions that are invalid are counted as `p1_unscored_cases`, not as critical under-prioritization. A valid P1 case assigned P2–P4 counts as critical under-prioritization. If no P1 case is valid, P1 recall is `n/a`. This policy makes sample coverage essential when interpreting scores.

## 8. Prompt and context accounting

The exact prompt text is reconstructed from the unchanged prompt builder and fixture, and its SHA-256 matches every saved `prompt_hash`. The P1 prompt is 2,503 UTF-8 bytes. Ollama's model-specific `prompt_eval_count` values are listed above. `num_ctx=4096`, `num_predict=512`, temperature 0 and seed 42 were used. The JSON schema was passed in the separate Ollama `format` field. The tool did not capture model-internal prompt templates or a packet-level HTTP trace.

## 9. Suspected implementation and evaluation problems

- The structured-output JSON schema does not express the cross-field rule that `primary_category_id` must be a member of `category_ids`; Pydantic catches it afterward. Three models violated that rule on the P1 case.
- Grounding checks reference text against source text but does not validate reference type. Qwen 7B's `D800009` as a registration was accepted as grounded because the string appears in the subject.
- The prompt gives broad P1 guidance but does not explicitly explain repeated urgent reminders with a blocked vehicle. Both schema-valid Qwen predictions chose P2. This is a prompt-development hypothesis, not a demonstrated cause.
- Intent IDs, flags, reference kinds and semantic quality of reasons are not directly scored; some false flags and intents therefore survive when the structure passes.
- The smoke set contains one P1 case. Valid-only semantic scores can look strong when that case is invalid; the report now shows unscored P1 counts. The synthetic fixture cannot establish production accuracy.
- There was no explicit `system` parameter in `/api/generate`; a hidden Ollama or model template cannot be represented as an exact system prompt from the saved data.
- Preflight bounds the prompt text by UTF-8 bytes and checks `prompt_eval_count` afterward; it does not measure any internal grammar cost from the separate JSON schema.
