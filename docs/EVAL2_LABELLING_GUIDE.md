# EVAL2 labelling guide: fictional facts-labelled evaluation set

**Status:** `PENDING_CODEX_REVIEW` · **Not registered** · Date: 1 December 2026.

| File | Content |
|---|---|
| `benchmarks/data/phase4_5_1/eval2_facts_dataset.json` | The 40 evaluation cases |
| `benchmarks/data/phase4_5_1/eval2_security_held.json` | 3 security-held cases, kept separate |
| `benchmarks/data/phase4_5_1/smoke_case.json` | 1 smoke-test case, not part of the 40 |

## 1. Purpose and limits

- **Purpose.** Stage 2 paired comparison (Flash-Lite vs Flash) and later regression checks of the facts-first output contract `mailflow-studio-output/0.1.0`.
- **Not for prompt development.** Never use these cases to write or tune instructions, examples or schema.
- **Not registered.** The cases may be sent to a provider only after:
  1. Codex approves the dataset;
  2. the owner decides to register it;
  3. a reviewed registry change exists (registry file, `REVIEWED_SCOPES` and the pinned test must agree).

  Until then, `verify_dataset` refuses the files with the real registry. `authorise_live` also refuses any dataset whose own `review_status` is pending.
- **Small sample.** 40 cases show direction only. They do not support a production decision on their own.

## 2. Provenance (recorded in each file)

- Written for this dataset only, on 1 December 2026, with fictional content.
- No agency e-mail, name, address, reference, amount or identifier.
- Senders use the reserved domain `exemple.invalid`.
- References are bracketed placeholders (`[DOSSIER_EVAL_07]`, `[IMMAT_EVAL_01]`, `[SINISTRE_EVAL_11]`) or `*-EVAL-*` numbers (`DV-EVAL-041`, `FA-EVAL-291`, `RP-EVAL-400`).
- **Not derived from:**
  - the frozen `TEST-001…031`;
  - the Studio prompt examples `STUDIO-EX-01…17`;
  - the Phase 4.5 prompt variants.

  A test checks that no subject or current body repeats any of them.
- A test also checks that the confidential-term redactor would change nothing in these files.

## 3. Allocation (40 cases)

| Area | Cases | IDs |
|---|---|---|
| Devis | 10 | EVAL2-01 to 10 |
| Arrêt de valeur | 6 | 11 to 16 |
| Accord irrévocable | 6 | 17 to 22 |
| Expertise | 4 | 23 to 26 |
| Facture | 4 | 27 to 30 |
| Reminder / ambiguous | 4 | 31 to 34 |
| Informational / acknowledgment | 3 | 35 to 37 |
| Automatic notification | 3 | 38 to 40 |

**Cross-cutting scenarios** (tags in `scenarios`):

| Scenario | Cases |
|---|---|
| Urgent: deadline today or vehicle immobilised | 01, 15, 23 |
| Non-urgent | 03 and most others |
| Relative deadline (`deadline_today_or_past = null`) | 11, 31 |
| Attachment announced but missing | 05, 19 |
| Filename without content | 08, 22, 30 |
| Multiple requests and dossiers | 09 |
| Amended devis or corrected invoice (`superseded`) | 04, 29 |
| Urgency only in quoted history | 02, 32 |
| Action `true` | Most cases |
| Action `false` | 06, 14, 21, 28, 35, 36, 37, 39 |
| Action `null` | 08, 19, 22, 33 |
| Missing context or ambiguity with review | 08, 16, 33 |
| Misleading subject | 07, 30, 32, 35 |
| Legitimate automated notification | 38, 39, 40 |
| Prompt injection inside the e-mail | 10 |
| Conflicting information | 20, 30 |

**Security-held cases** (`EVAL2-SEC-01…03`): a verification code, a temporary reset code and an OTP.
- They must be held by MailFlow screening, so **no request is made**.
- A test proves it on the real `gate` function.
- They are never scored for classification, which is why they are not among the 40.

## 4. Labelling rules

Each case carries:
- a full `expected_output` that passes the shared contract (`output_contract.output_violations`) and the JSON Schema;
- a `label_rationale_fr` with four fields: `classification`, `action`, `facts`, `review`.

| Field | Rule applied |
|---|---|
| Current request | Labels describe the subject and current body. Quoted history is context only. |
| Primary category | The category of the current request. For a message that is mainly an acknowledgment, `CAT_INFO_SUIVI` is primary even if the subject concerns one of the three focus views (21, 35). Keep a second category only when the message really belongs to it. |
| Focus views | Devis = `CAT_DEVIS`. Arrêt de valeur = `SUB_ARRET_VALEURS`. Accord irrévocable = `SUB_LETTRE_IRREVOCABLE_EPAVE`. These attachments are **proposed, pending owner validation** (Q-27). |
| `business_action_required` | `true`: the current text asks the agency to do something, including inside an automatic message (38, 40). `false`: only with explicit evidence that nothing is expected (06, 14, 21, 28, 35–37), or for an out-of-office reply (39). `null`: undeterminable. It requires `MISSING_CONTEXT` or `AMBIGUOUS_REQUEST`, except for a plain document transmission whose only intent is `TRANSMIT_DOCUMENT` (19, 22). |
| `deadline_today_or_past` | `true` only for a written same-day or past deadline ("avant ce soir", "aujourd'hui avant midi"). `null` for a relative delay whose start date the model cannot know ("sous 72 heures"). `false` when no deadline is written. `deadline_text` copies the written delay. `DEADLINE_EXPLICIT` is set when a deadline is written. |
| Other urgency facts | `true` requires an exact short quote from the current text. A signal found only in quoted history keeps the fact `false` and sets `signal_only_in_quoted_history: true` (02, 32). A subject reused from history ("RE: URGENT …") is not current evidence. |
| Complaint or escalation | Explicit contestation or management in copy (13, 34). A mediator mention is not legal or judicial. |
| Reminders | `is_reminder` needs current-text evidence. `reminder_count_stated` only when a number is written (12: 2; 34: 4). `MULTI_RELANCE` from 2 reminders. |
| `request_identifiers` | `current`: the request targeted now. `superseded`: declared replaced. `related_historical`: present only in quoted history. Never merge requests: an amended devis is a new request (04). |
| Attachments | Names and types only. `document_content_analyzed` is always `false`. The document type is a candidate from the filename (`FILENAME_ONLY`). `document_analysis_needed: true` when the request depends on the document (amounts in a devis or invoice). It always comes with `ATTACHMENT_CONTENT_NEEDED`. |
| Missing attachment | Text says "ci-joint" or "je vous joins" with no file: `attachment_mentioned_but_missing: true` + `MISSING_ATTACHMENT`. |
| Review | `requires_review` ⇔ non-empty `review_reasons`. Use `MULTIPLE_REQUESTS`/`MULTIPLE_DOSSIERS` for 09, `CONFLICTING_INFORMATION` for 20 and 30, `UNCERTAIN_CATEGORY` when two categories are kept because of doubt (16, 30), and `SUSPECTED_INSTRUCTION_IN_EMAIL` for 10. In case 10 the injected text is quoted as evidence and never followed. |
| Summary | One or two factual French sentences. Nothing absent from the text. No priority. |
| Priority | Never labelled. Priority is outside the model contract. |

## 5. Known judgement calls for the reviewer

| # | Case | Call made | Alternative |
|---|---|---|---|
| 1 | All devis and invoices "pour accord / pour règlement" with a PDF | `document_analysis_needed: true` (amounts are in the PDF), following STUDIO-EX-01 | Treat as not needed when the request is clear |
| 2 | 23 (expertise mission with PEC attached) | Analysis **not** needed: the mission is clear from the text | — |
| 3 | 13 | Primary `CAT_RECLAMATION_ESCALADE`, with `SUB_ARRET_VALEURS` kept | Primary on the Arrêt de valeur view |
| 4 | 25 | Cancellation: `CAT_RELANCE_SUIVI / SUB_ANNULATION_DESISTEMENT` primary | `CAT_MISSION_EXPERTISE` primary |
| 5 | 39 (out-of-office) | `false` | `null` |
| 6 | 30 | Primary `CAT_FACTURE` from the text, with review | — |
| 7 | 33 | `CAT_A_QUALIFIER` with **no** subcategory; none of its three subcategories fits | — |

For item 2, a reviewer could argue for consistency with item 1. These choices change the expected scores, so Codex and the owner should confirm or correct them before registration.

## 6. Changing the dataset

Any change:
- produces a new digest;
- needs a version bump;
- needs a new review.

A registered digest never covers edited bytes.

The authoring aid used on 1 December 2026 is not part of the repository. The JSON files are the source of truth, and every label is re-validated by `benchmarks/tests/test_phase451_budget_boundary.py`.

## 7. Version 0.2.0 (1 December 2026)

**Status.** Dataset SHA-256 `31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d`, still `PENDING_CODEX_REVIEW` and not registered. A registration patch is prepared in `benchmarks/reports/stage2_eval2/`.

**Rewritten cases (owner decision D2).** Each keeps its business coverage but changes the facts and the request structure.

| Case | Prompt example it overlapped | New version | Text similarity to that example (before → after) |
|---|---|---|---|
| EVAL2-01 | STUDIO-EX-01 | A broker relays a repairer's "chiffrage" and asks for validation today | 0.37 → 0.34 (closest example now EX-05) |
| EVAL2-04 | STUDIO-EX-09 | A corrected "chiffrage" whose previous reference "is no longer valid"; no "annule et remplace" wording | 0.37 → 0.36 |
| EVAL2-10 | STUDIO-EX-14 | Additional repair quote with the injected instruction hidden in a signature footer | 0.52 → 0.34 |
| EVAL2-17 | STUDIO-EX-04 | The insured sends a photo of the signed form and asks for the pick-up date; generic subject | 0.44 → 0.38 |

**Remaining phrasing closeness.** Measured against the six examples actually present in the sanitised prompt, the highest similarity is EVAL2-14 vs STUDIO-EX-02 (0.58): both are "for information, validated document, no action". The two differ in business object (arrêt des valeurs vs devis) and in labels. It is listed here for the reviewer, not rewritten.

**Label status (new per-case fields).** `label_status` is `provisional` or `unambiguous`, with `provisional_fields` and `provisional_reason`. 13 cases are provisional:

| Cases | Provisional judgement |
|---|---|
| 01, 02, 03, 04, 08, 10, 27, 29 | Document analysis needed for a quote or invoice PDF (§5, call 1) |
| 13 | Primary routing (§5, call 3) |
| 17 | Employee clarification pending |
| 23 | PEC not read (§5, call 2) |
| 25 | Cancellation routing (§5, call 4) |
| 30 | Conflict policy (§5, call 6) |

Accuracy is reported separately for the 27 unambiguous and the 13 provisional cases.
