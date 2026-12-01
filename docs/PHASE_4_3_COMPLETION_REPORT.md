# Phase 4.3 completion report — Workspace Studio knowledge package

> **Superseded in part by Phase 4.3.1 (01/12/2026).** Codex's review found raw organisation names in `MANIFEST.json` (excluded from the confidentiality scan), conflicting reminder guidance (EDGE-30), two examples contradicting the review rule, a mixed request-identifier list, P1–P4 recommendations in model-facing rules and a circular Phase 4.4 plan. All are corrected in [PHASE_4_3_1_COMPLETION_REPORT.md](PHASE_4_3_1_COMPLETION_REPORT.md); the package described below has been regenerated. This report is kept unchanged as the Phase 4.3 record.

**Date:** 30 November 2026 · **Package:** `0.1.0-draft.1` · **Output contract:** `mailflow-studio-output/0.1.0` · **KB:** 1.1.2-draft.1 · **PRD:** 0.2.2 · **Status:** offline deliverable submitted for independent Codex review; nothing uploaded to Drive or Workspace Studio, no workflow activated, no inference run. Not self-approved.

**Bottom line.** [`workspace-studio/`](../workspace-studio/README.md) contains a sanitized French knowledge package for Workspace Studio *Compétences*, **generated** from Git by `tools/build_studio_package.py`. The canonical knowledge base stays the source of truth.

- **Contents.** 12 generated files: skill instructions, 7 knowledge files, a workflow prompt, a JSON output schema, a README and a manifest.
- **Reproducible.** Regeneration is byte-for-byte identical, also under 4 different hash seeds.
- **Validated offline.** `tools/validate_studio_package.py` passes **48/48 checks**: canonical coverage (19/83), traceability, schema validity, 15 fictional examples, isolation from the frozen set, confidentiality, PRD and decision consistency, statuses.
- **Limitations.** Workspace Studio's real limits and formats are **unverified**. The Gmail-triggered Studio path still receives raw e-mail before any MailFlow screening; that architectural blocker is unchanged.

## 1. Canonical sources and versions

`MANIFEST.json` records the SHA-256 of each of the 16 sources read (12-character prefixes shown):

| Source | Version | SHA-256 |
|---|---|---|
| `knowledge-base/*.json` (9 files) | 1.1.2-draft.1 | e.g. `taxonomy.json` `1f4ecc64d3dd`, `classification_rules.json` `656f883c9f71`, `priority_rules.json` `cb895c8e11eb` |
| `docs/PRD.md` | 0.2.2 | `a13e8b9ce867` |
| `docs/ARCHITECTURE_DECISIONS.md` | — | `b776062474f7` |
| `docs/DECISION_LOG.md` | — | `409992eaee3d` |
| `workspace-studio/authoring/` (skill, workflow, security, examples) | — | `257512dac0c3`, `0a227dd096f0`, `ebe694c1320a`, `6f3f7fdb1aeb` |

The original business audits (A1–A3, J1–J5) and the employee interview (INT-20261130) enter **through the knowledge base**, which already integrates them. The package cites their source IDs per category, rule and term; the PDFs themselves were not re-read.

The employee needs table (EC-01…EC-10) and the ADR status rows are copied verbatim from the PRD and the register, and the validator checks that they are identical.

## 2. Package structure

| File | Built from | Role |
|---|---|---|
| `SKILL_INSTRUCTIONS.md` | `authoring/skill_instructions.fr.md` | Reusable French method: current vs quoted content, action, facts with evidence, reminders, attachment metadata, summary, uncertainty, limits |
| `01_CLASSIFICATION_TAXONOMY.md` | `taxonomy.json` | 19 categories / 83 subcategories with definitions, inclusion and exclusion criteria, confusions, anonymised examples, statuses; the 3 employee focus views (Devis, Arrêts de valeur, Accords irrévocables) with importance `EMPLOYEE_CONFIRMED` and ID mapping `PROPOSED / PENDING_VALIDATION` |
| `02_BUSINESS_RULES.md` | `classification_rules.json`, `edge_cases.json`, `attachment_types.json` | 22 candidate rules (status, basis, method; HEUR_REMINDER_GROUPING shown as **disabled**), 43 edge cases, attachment-metadata interpretation |
| `03_PRIORITY_SIGNALS.md` | `priority_rules.json`, `taxonomy.json` | Facts to extract, tri-state semantics, invariants, importance ≠ urgency, reminders and instance identity; facts-first stated as `PROPOSED_DESIGN_PRINCIPLE`, "proposé, non démontré" |
| `04_BUSINESS_GLOSSARY.md` | `business_glossary.json` | 27 terms, hypotheses flagged |
| `05_SENDER_PATTERNS.md` | `sender_patterns.json` | 10 sender families only |
| `06_CLASSIFICATION_EXAMPLES.md` | `authoring/examples.json` | 15 fictional examples with input and full expected JSON |
| `07_SECURITY_INSTRUCTIONS.md` | `authoring/security_instructions.fr.md` + KB `security_policy` | Untrusted content, no actions, secrets, no invention, **limits of prompt instructions** |
| `WORKFLOW_PROMPT.md` | `authoring/workflow_prompt.fr.md` + taxonomy | Per-e-mail task: runtime variables, `<email_non_fiable>` wrapper, output rules, all allowed identifiers |
| `OUTPUT_SCHEMA.json` | Generated from KB vocabularies | JSON Schema 2020-12 |
| `MANIFEST.json`, `README.md` | Generated | Sources, hashes, sizes, token estimates, redaction counts, exclusions; usage and statuses |

**Why `authoring/` exists.** The skill text, workflow prompt, security text and examples are new reviewed content with no home in the KB. They are kept as Git sources, and the generator assembles them with KB content; generated files are never edited by hand.

**Runtime vs build-time placeholders.** Runtime variables (`{{message_ref}}`, `{{current_body}}`, …) stay in `WORKFLOW_PROMPT.md`. Build-time placeholders (`{{ALLOWED_IDENTIFIERS}}` and similar) are filled in by the generator.

## 3. Sanitization

- **Excluded fields.** Sender domains, the observed-organizations section, interlocutor-specific expressions, a private-reference field, regexes and their synthetic examples, legacy default priorities, the P1–P4 level definitions and the draft priority mapping. The full list is in `MANIFEST.json → excluded_fields`.
- **Redaction.** Applied to every KB string except identifiers. It replaced 6 e-mail addresses, 115 domains and 81 organization names; the denylist and counts are in the manifest.
- **Kept on purpose.** Public webmail domains, because the KB notes that agents use them. Portal names embedded in canonical IDs (OmegaFlow → `SUB_OMEGAFLOW`), so that every canonical identifier is preserved.

## 4. Output contract (facts first, proposed)

`OUTPUT_SCHEMA.json` supports:

- **Classification.** Canonical categories (multi-label), subcategories, intents and flags.
- **Action and summary.** Action required as `true` / `false` / `null`, and a short French e-mail summary (≤ 400 characters).
- **Facts.**
  - Business references with kind and source.
  - Urgency facts (deadline, immobilised vehicle, complaint, legal, signal only in quoted history).
  - Reminder signals, including `request_instance_ids`; the model never merges messages.
- **Attachments and review.**
  - Attachments, with document type inferred from `FILENAME_ONLY` or `EMAIL_TEXT`.
  - Attachment mentioned but missing.
  - `document_analysis_needed`.
  - `document_content_analyzed`, which is the constant `false`.
  - `requires_review` with the reason codes.
- **Evidence.** Each item has an ID, a source (`SUBJECT`, `CURRENT_BODY`, `QUOTED_HISTORY`, `ATTACHMENT_METADATA`; `DOCUMENT_CONTENT` is reserved and forbidden in this flow) and a quote.

**No priority field.** Under the proposed facts-first design (ADR-006, *Proposed*), priority would be computed by a Python policy that still requires comparative validation (Phase 4.5).

**Reused vs new vocabulary.**
- Reused from the KB: category, subcategory, intent, flag and document-type enumerations, and reference kinds (`extraction_patterns.json` fields).
- New in Phase 4.3, marked *proposed*: review reasons, four added reference kinds and the attachment basis values.

## 5. Fictional examples

15 examples, `STUDIO-EX-01…15`, one per required scenario:

| # | Scenario | # | Scenario |
|---|---|---|---|
| 01 | Devis to treat (immobilised vehicle) | 09 | Amended devis, same dossier (new instance, no grouping) |
| 02 | Devis for information (action false) | 10 | Attachments announced but missing |
| 03 | Arrêt de valeur | 11 | Acknowledgment; urgency only in quoted history |
| 04 | Accord irrévocable | 12 | Complaint with relative deadline |
| 05 | New expertise request | 13 | Ambiguous request, opaque attachment |
| 06 | Invoice transmission (action null) | 14 | Prompt injection (ignored, sent to review) |
| 07 | Repeated reminders (count stated) | 15 | Authentication-only (code never reproduced) |
| 08 | Two requests, two dossiers | | |

**Fictional data.** Senders use `@exemple.invalid`; references, plates, names and codes are bracketed placeholders (`[DOSSIER_FICTIF_A]`, `[IMMAT_FICTIVE_1]`, `[CODE_FICTIF]`) or `DV-FICTIF-xx`. Expected outputs are developer-written proposals, not validated by the employee.

**Frozen set.** None was derived from the frozen set: 0 six-word overlaps with `TEST-001…031`, and no `TEST-` identifiers anywhere in the package.

## 6. Offline validation (`tools/validate_studio_package.py`, 48/48 PASS)

Full output: [PHASE_4_3_PACKAGE_VALIDATION.txt](PHASE_4_3_PACKAGE_VALIDATION.txt).

| Area | Checks |
|---|---|
| Reproducibility | Fresh build equals files on disk (12/12); source and output SHA-256 values in the manifest are current; versions match |
| Coverage | 19/83 IDs present in 01 and the workflow prompt; schema enums equal the KB vocabularies exactly; no ID outside the canonical taxonomy |
| Traceability | Every generated Markdown file has a header citing hashed sources; every KB rule, edge-case, term and family ID is present; no rule ID outside the KB |
| Schema | Only a supported keyword subset is used; top level closed; no `priority`; `document_content_analyzed` constant `false` |
| Examples | Valid against the emitted schema with a stdlib subset validator (`jsonschema` is not installed and none was added). Semantic checks: every evidence quote found verbatim in its declared source, `true` facts carry evidence, references appear in their source, subcategories belong to selected categories, attachments match the input, no secret placeholder reproduced, all 15 scenarios present, rendered exactly in 06 |
| Frozen set | No 6-word shingle overlap with the 31 frozen test cases; no `TEST-` identifiers |
| Confidentiality | No label of any KB-observed domain; no non-public domain; e-mails only on `exemple.invalid` or masked public webmail; no audit organization name or agency name; no plate (KB plate regex); no phone; no 6+ digit run; no credential-like value (MailFlow screening patterns) |
| PRD and decisions | README reproduces PRD §0.1 EC rows verbatim; EC-05 email summary = reported requirement, EC-07 document summary = subject to feasibility; skill requires a factual French summary and never claims document analysis; ADR rows copied verbatim; ADR-003 and ADR-006 remain *Proposed*; facts-first presented as proposed, not validated |
| Statuses | Every category block shows `PENDING_HUMAN_VALIDATION`; reminder grouping shown as disabled; focus views keep importance and mapping provenance |

**Mutation check** on scratch copies. Each planted defect was caught by the relevant check:
- a hand-edited generated file;
- a real insurer domain in an authored source;
- a plate and a phone number in an example;
- an invented evidence quote;
- a subcategory outside its category;
- a KB edit without rebuild.

**Size, estimated.** Method: `ceil(max(chars/4, words×1.3))`. No Gemini tokenizer is available offline, so treat these as approximate.

| Part | Estimated tokens |
|---|---|
| All upload candidates | ~37,300 |
| Skill instructions + knowledge files | ~31,000 |
| Workflow prompt, before the e-mail is inserted | ~2,250 |
| Largest files: 02 / 06 / 01 | ~8.4k / ~8.0k / ~7.1k |

Workspace Studio's instruction, knowledge-file and prompt limits are **unverified**, so the package may need splitting or trimming once they are known (Phase 4.4, E7).

## 7. Phase 4.4 plan (documented, not executed)

[PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md) sets out eight experiments, each with method, success criterion and prerequisites, synthetic data only:

- E1 — pre-inference screening feasibility in Studio
- E2 — backend-controlled invocation
- E3 — secure webhook authentication
- E4 — Gmail message ID compatibility
- E5 — duplicate and missing-result reconciliation
- E6 — execution quotas
- E7 — skill knowledge ingestion and runtime formats
- E8 — structured-output reliability

## 8. Limitations and open points

- **Raw e-mail in the Studio flow.** The Gmail-triggered Studio path gives Gemini the raw e-mail before MailFlow screening. The package's security instructions do not compensate, and no real e-mail may use this flow until E1 shows a screened path.
- **Unverified Studio behaviour.** Supported runtime formats (Markdown, JSON, Google Docs), size limits, structured-output support (including type unions such as `["boolean","null"]`) and behaviour after a Drive file changes have not been checked.
- **Content not validated.** Taxonomy, rules, view mappings (Q-27), floors (Q-26), reminder method (Q-28), summary format (Q-29) and the expected example outputs remain proposals pending the employee workshop.
- **Unmeasured model behaviour.** The examples and prompt have not been run against any model, so instruction-following, JSON validity, evidence fidelity and injection resistance are unknown.
- **Rebuild after source edits.** The package must be regenerated after any change to its sources, including `DECISION_LOG.md` and `PRD.md`. `--check` and the validator fail until it is.
- **Validator scope.** The confidentiality scan is pattern- and denylist-based and does not prove that no sensitive information remains. The redaction denylist is maintained by hand.

## 9. Files (Part B)

**New.**
- Tools: `tools/build_studio_package.py`, `tools/validate_studio_package.py`
- Package: `workspace-studio/` (12 generated files and 4 files in `authoring/`)
- Docs: `docs/PHASE_4_3_PACKAGE_VALIDATION.txt`, `docs/PHASE_4_4_INTEGRATION_PLAN.md`, this report

**Modified.**
- `docs/STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md` (implementation banner)
- Shared with Part A: `README.md`, `docs/DECISION_LOG.md` (D49, *Proposed*), `docs/ROADMAP.md`, `docs/SOURCE_REFERENCE.md`

**Not modified.** Knowledge base, PRD, ADRs, frozen datasets, historical artifacts, `.git`.

## 10. Reproduce (repository root, offline)

```bash
export PYTHONDONTWRITEBYTECODE=1
python -X utf8 tools/build_studio_package.py --check      # REPRODUCIBLE, writes nothing
for s in 0 1 12345; do PYTHONHASHSEED=$s python -X utf8 tools/build_studio_package.py --check; done
python -X utf8 tools/validate_studio_package.py           # 48/48 PASS
python -X utf8 tools/validate_knowledge_base.py           # PASS, 1,380 checks
python -X utf8 tools/check_docs_consistency.py            # PASS
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider   # 198 passed
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider       # 198 passed
python -X utf8 benchmarks/tools/reproduce_phase422_closure.py
python -X utf8 benchmarks/tools/verify_historical_exports.py
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
```

Safety snapshot taken before this work: `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.2.2-closure-4.3-20261130T2316Z.tar.gz` (SHA-256 `d33031fb…7273b`, sidecar `OK`).

## 11. For Codex to review

1. Whether the authored/generated split respects "derived artifact, not an independently maintained knowledge base".
2. The redaction denylist and the exclusions.
3. The facts-first output contract and its new vocabularies.
4. The expected outputs of the 15 examples.
5. The token estimates and the unverified Studio limits.
6. The Phase 4.4 experiment design.
