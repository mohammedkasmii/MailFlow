# Phase 4.3.1 completion report — final knowledge-package corrections

**Date:** 1 December 2026 · **Package:** `0.1.0-draft.1` (regenerated) · **KB:** 1.1.3-draft.1 · **PRD:** 0.2.3 · **Status:** submitted for independent Codex review; not self-approved. Phase 4.2.2 was not reopened: no change to the screening code, the registry or their tests. Nothing was uploaded or activated, and no inference was run.

**Bottom line.**

- **Findings.** All six Codex Phase 4.3 findings were reproduced on the pre-4.3.1 snapshot and are corrected.
- **Confidentiality.** Generated files, including `MANIFEST.json`, contain no raw organization name, domain, named system or organization code. Validation now scans **every** generated file, and 25 new regression tests prove that a planted name in the manifest, README, backend file or a knowledge file fails validation.
- **Content conflicts.** EDGE-30 now requires a validated request-instance identity. The examples follow the document-review rule. Request identifiers are split into current, superseded and historical. P1–P4 guidance has left model-facing files.
- **Phase 4.4 plan.** Rewritten as a six-step sequence with explicit evidence and pass, fail, inconclusive and stop conditions.
- **Validation.** 223/223 tests pass in default Windows encoding and in UTF-8 mode. KB validator: 1,386 checks. Docs validator passes. Package validator: 58/58. The build is byte-identical under four hash seeds. 161/161 historical hashes match; frozen datasets and `.git` are unchanged.

## 1. Resolution of the six findings

Evidence: `docs/evidence/phase4_3_1/REPRODUCTION_BEFORE.json` (pre-4.3.1 snapshot) and `REPRODUCTION_AFTER.json`, both from `tools/reproduce_phase431_findings.py`. The probe output is content-free.

| # | Codex finding | Before | After | Status |
|---|---|---|---|---|
| 1 | **High** — raw organization names, including the agency name, in `MANIFEST.json`; manifest excluded from the scan | 38 redaction-map terms in the manifest; `organisation_terms` key present; validator excluded the manifest; names also in 01, 02, 04 and 05 (systems and codes) | 0 terms in any generated file; no denylist key; all 13 generated files scanned | **Corrected, pending review** |
| 2 | **High** — Phase 4.4 plan circular (E1 ↔ E2); proof by absence in the output | Circular; no observation of the real model input; no inconclusive outcome | Six steps in the required order; structural plus observation proof; pass, fail, inconclusive and stop per step; rejection rule in favour of direct Gemini | **Corrected, pending review** |
| 3 | **Medium** — EDGE-30 treats same dossier + same request type as proof of the same request | Relied on reference + type | Requires a validated request-instance identity; same thread, dossier and type are insufficient, alone or combined; amended quote or new request stays separate. EDGE-40 aligned the same way | **Corrected, pending review** |
| 4 | **Medium** — EX-01 and EX-09: document analysis needed but no review | Both contradictory | Both `requires_review: true` with `ATTACHMENT_CONTENT_NEEDED`; cross-field validator added | **Corrected, pending review** |
| 5 | **Medium** — EX-09 mixes current and superseded quote numbers | Single list `["DV-FICTIF-02","DV-FICTIF-01"]` | `request_identifiers.current = ["DV-FICTIF-02"]`, `superseded = ["DV-FICTIF-01"]`; `related_historical` demonstrated in EX-11 | **Corrected, pending review** |
| 6 | **Low** — P1–P4 recommendations in model-facing guidance | 37 mentions in 6 model-facing files | 0. The 45 clauses moved to `BACKEND_PRIORITY_POLICY_PROPOSED.md` (non-upload) with their KB location; canonical KB unchanged | **Corrected, pending review** |

## 2. Corrections in detail

### 2.1 Confidentiality (finding 1)

**Internal redaction map.** Raw names live **only** in the internal source `tools/confidential/studio_redaction_map.json` (SHA-256 `304f7b7cec51…`). It holds organizations, named systems and organization codes, and is never copied into `workspace-studio/`. The manifest records only its path, hash, anonymous labels used and counts.

**Anonymous labels.**
- Organizations become stable labels such as `[ASSUREUR_A]`, `[COURTIER_B]` or `[CABINET]`.
- Domains become `[DOMAINE_<label>]`, so sender-specific exceptions keep their meaning. For example: "same insurer domain hosts head office and agencies: [DOMAINE_ASSUREUR_A]…".
- Named systems become `[APPLICATION_METIER_INTERNE]` (Wexia/Workday) and `[PORTAIL_A]`…`[PORTAIL_D]`. Organization-specific codes become `[CODE_ORGANISATION]`.
- Glossary terms consisting of organization codes (`GLOS_016`, `GLOS_021`) are **excluded** from upload candidates until the owner authorizes them.
- Short acronyms and codes are matched case-sensitively, so the French word "vas" is not touched.

**Counts and outcome.** Replacements in this build: 6 e-mail addresses, 115 domains, 83 organizations, 67 named systems and 26 organization codes. 45 priority clauses were moved.

**Validator changes.**
- `confidentiality_findings()` runs on each generated file, including `MANIFEST.json`, `README.md` and the backend file.
- It checks: map terms and domains, labels of KB-observed domains, non-public domains, e-mail addresses, plates, phones, long digit runs and credential-like values.
- Findings are reported by index or category and **never echo a raw name**.
- A separate check rejects a manifest carrying a raw denylist.

**Two defects found by the new scan and fixed.**
1. The redactor treated any all-caps word as a canonical identifier, so the standalone glossary variants `ARDEX` and `OMEGA` were not redacted. Identifiers are now recognized only when compound (`SUB_OMEGAFLOW`), plus the bare levels `P1`–`P4`.
2. Several repository files have CRLF line endings, some because earlier patch scripts rewrote them with Python's platform default. That made the build depend on line endings. The generator now normalizes CRLF to LF when reading (the manifest still hashes raw bytes), and `--check` and the validator compare exact bytes.

### 2.2 Reminder grouping (finding 3)

- **Canonical KB, version 1.1.3-draft.1.** EDGE-30 and EDGE-40 are rewritten; the old texts are kept as `superseded_expected_behavior_1_1_2`. All nine resources are version-aligned with a revision-history entry; README and PRD labels are updated, and the PRD revision note 0.2.3 is label only.
- **KB validator rule.** Any edge case that mentions grouping must require request-instance identity or forbid grouping. A regression test restores the old EDGE-30 text and confirms the KB validator fails.
- **Unchanged.** Grouping stays disabled, `affects_workload_counters` is false, and the existing checks are kept.

### 2.3 Document analysis and human review (finding 4)

- **Rules.** Document content is never available in this flow, so `document_analysis_needed = true` ⇔ review reason `ATTACHMENT_CONTENT_NEEDED`, and that requires `requires_review = true` and an attachment present or announced. Likewise `attachment_mentioned_but_missing = true` ⇔ `MISSING_ATTACHMENT`.
- **Where they live.** The rules are written into the skill and workflow prompt and enforced by `contract_violations()`.
- **Instructions.** They state that an attachment being present is not an attachment being analyzed.

### 2.4 Request identifiers (finding 5)

- **Schema.** The new top-level `request_identifiers` object has three lists:
  - `current`: the request targeted by the current text;
  - `superseded`: declared replaced or cancelled by the current text;
  - `related_historical`: present only in the quoted history.

  `reminder_signals.request_instance_ids` is removed. The schema description, skill and prompt state that identifiers are never sufficient to merge requests.
- **Validator rules.** The three lists are disjoint. `current` and `superseded` must appear in the current subject or body. `related_historical` must appear only in the quoted history. `superseded` requires a `current`.
- **Examples.** EX-07, EX-09 and EX-11 updated.

### 2.5 Facts first (finding 6)

- **Removal.** The generator removes every clause carrying a P1–P4 level from model-facing text; parenthetical level labels are removed while the clause is kept. Each removed clause is recorded with its KB path in `BACKEND_PRIORITY_POLICY_PROPOSED.md`, a generated, non-upload, non-model-facing file. That file also holds the proposed principle, the draft mapping, the historical level definitions and the policy invariants.
- **Authored texts.** "No priority level" wording, with no P1–P4. The output schema has no priority field.
- **Check.** `priority_mentions()` fails if any model-facing file contains a level, except quoted e-mail input in 06, which is data (example 14's injection text).
- **Side effect.** Some moved clauses also carried non-priority advice, such as "explicit state + review" for unreadable documents. That advice is now only in the backend file and the canonical KB, and may need re-adding as fact-only wording during the employee workshop.

### 2.6 Phase 4.4 plan (finding 2) and optimization plan

- **Phase 4.4 plan.** [PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md) follows six steps:
  1. capability discovery;
  2. one bounded fictional input-boundary test with canaries;
  3. secure delivery and correlation;
  4. reconciliation;
  5. quotas, ingestion and refresh;
  6. structured-output reliability.

  **Boundary evidence.**
  - A pass needs both a controlled data path (exported workflow configuration with no Gmail or Drive read path) and an observed model-bound input that equals the screened payload by hash, with 0 canaries.
  - A missing observation gives "inconclusive", never "pass".
  - A label applied after screening is explicitly insufficient.

  **Rejection rule.** If step 1 or 2 fails or stays inconclusive, recommend rejecting the current Studio architecture for real mail and prioritizing direct Gemini integration.
- **Optimization plan.** [STUDIO_PACKAGE_OPTIMIZATION_PLAN.md](STUDIO_PACKAGE_OPTIMIZATION_PLAN.md) describes three variants: A, the complete reference and diagnostic upper bound; B, the compact operational package and preferred candidate; C, minimal instructions as a control. **None are built.** Building waits until Studio is shown to be architecturally viable.

## 3. New regression tests (`benchmarks/tests/test_phase431_studio_package.py`, 25)

- **Committed package.** Validates (58/58); the build is deterministic and LF-only.
- **Planted names.** A confidential name planted in `MANIFEST.json`, `README.md`, `BACKEND_PRIORITY_POLICY_PROPOSED.md` or `01_…` makes the **real validator** fail on a temporary repository copy, and the name does not appear in the output. 4 cases.
- **Old denylist key.** A manifest with a raw denylist key fails.
- **Case-sensitive codes.** Flagged in uppercase only; ordinary French words pass.
- **Cross-field rules.** Codex's EX-01 contradiction and three variants rejected; document analysis without an attachment rejected; missing attachment without its reason rejected.
- **Identifier rules.** Overlap, superseded alone, superseded mislabelled as historical, and an invented current ID are all rejected; the schema has three distinct lists and no merge field.
- **Facts first.** No levels in model-facing files; injected `P2` detected; quoted e-mail input not flagged; moved clauses equal the backend table rows; backend file not an upload candidate.
- **EDGE-30.** Reverting to the old text fails the KB validator; the canonical text requires instance identity.

Test files read confidential terms from the internal map at run time and contain no raw names.

## 4. Validation

| Check | Result |
|---|---|
| Offline suite, default Windows encoding (`cp1252`, `utf8_mode 0`) | **223 passed** |
| Offline suite, UTF-8 mode (`utf8_mode 1`) | **223 passed** |
| KB validator | PASS, **1,386** checks (6 new edge-case checks); 19 categories / 83 subcategories / 22 rules |
| Docs consistency | PASS (KB 1.1.3-draft.1 consistent across resources, README and PRD) |
| Studio package validator | **58/58 PASS**, output in `docs/evidence/phase4_3_1/PACKAGE_VALIDATION.txt` |
| Deterministic rebuild | `--check` REPRODUCIBLE under `PYTHONHASHSEED` 0, 1, 12345 and random; every source change reflected in the manifest (17 sources, including the internal map by hash only; corrected at Phase 4.3 closure, originally stated as 18) |
| Confidentiality, every generated file (13) | 0 findings |
| Cross-field and identifier validation of examples | 15/15 pass |
| Historical artifacts | 161/161 SHA-256 match |
| Frozen datasets | Unchanged (`248715…`, `e799aa…`, `1b4e4d…`) |
| Historical prompt exports | 7/7 regenerate; the pre-existing Phase 3 reason-label drift is unchanged |
| `.git` | 3 files, unchanged |

**Size.** About 38,068 tokens for upload candidates, up from 37,276 because of longer labels and added rules. Skill plus knowledge files: about 31,466. Workflow prompt: about 2,335. These are heuristic estimates. Studio limits are unverified.

## 5. Files

**New (8).**
- `tools/confidential/studio_redaction_map.json` (internal)
- `tools/reproduce_phase431_findings.py`
- `benchmarks/tests/test_phase431_studio_package.py`
- `docs/STUDIO_PACKAGE_OPTIMIZATION_PLAN.md`
- `docs/evidence/phase4_3_1/`: `REPRODUCTION_BEFORE.json`, `REPRODUCTION_AFTER.json`, `PACKAGE_VALIDATION.txt`
- `workspace-studio/BACKEND_PRIORITY_POLICY_PROPOSED.md`

Plus this report.

**Modified (36).**
- Tools: `tools/build_studio_package.py`, `tools/validate_studio_package.py`, `tools/validate_knowledge_base.py`
- Knowledge base: 9 resources (EDGE-30, EDGE-40, version alignment)
- Package: 12 regenerated files and 4 authored sources
- Docs: `PRD.md` (label and revision note), `README.md`, `DECISION_LOG.md` (4.3.1 table), `ROADMAP.md`, `SOURCE_REFERENCE.md`, `PHASE_4_4_INTEGRATION_PLAN.md` (rewritten), `PHASE_4_3_COMPLETION_REPORT.md` (banner only), `VALIDATION_REPORT.txt`

**Not modified.**
- Phase 4.2.2 screening code, registry and their tests
- Frozen datasets, historical artifacts and original source materials
- `.git`

The pre-change safety snapshot is `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.3.1-20261130T2351Z.tar.gz` (SHA-256 `69b6d523…d3314`, sidecar `OK`).

## 6. Remaining owner decisions

1. Whether named systems and portals may be named in the package. Canonical identifiers embedding them (`SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO`, `DET_OMEGA_INFO`, `SUB_QUITTANCE_HIFAD_SIGNEE`) are unchanged and remain visible.
2. Whether the organization-code glossary terms may be restored.
3. The confidentiality classification of the industry procedure and body names that were kept (HIFAD, CID, FMSAR, Amane Auto Express).
4. Approval of the anonymous-label scheme and of the denylist contents, which are maintained by hand.
5. Whether advice lost with moved priority clauses should be re-worded as facts.
6. Authorization for Phase 4.4 step 1 (capability discovery). No experiment is authorized by this phase.

## 7. Limitations

- **Pattern-based scan.** Confidentiality checks combine a denylist and patterns. They do not detect private prose without a recognizable pattern, and the denylist is only as complete as the audit-derived lists.
- **Untested behaviour.** Example outputs and instructions remain developer proposals; no model has been run against them.
- **Architectural blocker.** The Gmail-triggered Studio path still sends raw mail to Gemini before screening. Real e-mails and attachments remain **NO GO**.

## 8. Reproduce (repository root, offline)

```bash
export PYTHONDONTWRITEBYTECODE=1
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider   # 223 passed
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider       # 223 passed
python -X utf8 tools/validate_knowledge_base.py            # PASS, 1,386 checks
python -X utf8 tools/check_docs_consistency.py             # PASS
python -X utf8 tools/build_studio_package.py --check       # REPRODUCIBLE
for s in 0 1 12345; do PYTHONHASHSEED=$s python -X utf8 tools/build_studio_package.py --check; done
python -X utf8 tools/validate_studio_package.py            # 58/58 PASS
python -X utf8 tools/reproduce_phase431_findings.py        # after state
mkdir -p /tmp/pre431 && tar -xzf ~/MailFlow-safety-snapshots/MailFlow-pre-phase-4.3.1-20261130T2351Z.tar.gz -C /tmp/pre431 \
  MailFlow/workspace-studio MailFlow/knowledge-base MailFlow/tools MailFlow/docs/PHASE_4_4_INTEGRATION_PLAN.md
python -X utf8 tools/reproduce_phase431_findings.py --root /tmp/pre431/MailFlow   # before state
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
python -X utf8 benchmarks/tools/verify_historical_exports.py
```

The probe and the tests read confidential terms from `tools/confidential/studio_redaction_map.json` and print only counts and booleans.

## 9. For Codex to review

1. Completeness and labelling of the internal redaction map, and that no generated file reveals it.
2. The rewritten Phase 4.4 evidence standard and decision rule.
3. EDGE-30 and EDGE-40 wording.
4. The cross-field and identifier rules.
5. The list of priority clauses moved to the backend file.
6. The line-ending normalization in the generator.
