# Phase 4.2.1 completion report — targeted security corrections

> **Superseded in part by Phase 4.2.2 (30/11/2026).** Codex's review of this phase showed that literal escape sequences (`api_key`, `vérification`) still reached the model request and `prompts.jsonl`, that a case identifier could appear in a validation exception, and that legacy entry points accepted arbitrary datasets. See [PHASE_4_2_2_COMPLETION_REPORT.md](PHASE_4_2_2_COMPLETION_REPORT.md). The rest of this report is kept unchanged as the record of Phase 4.2.1.

**Date:** 30 November 2026 · **KB:** 1.1.2-draft.1 · **PRD:** 0.2.2 · **Status:** submitted for independent Codex review. This report does not approve its own work, Phase 4.3, live inference or real-mail processing.

**Bottom line.** Every Codex Phase 4.2 finding was reproduced on the unmodified code first, then corrected.

- **Leaks (both High findings).** The runner and the prompt export now pass through **one** pre-inference gate. All six fictional credential leaks Codex described now stay out of the serialized model request, `prompts.jsonl`, checkpoints, logs, console and exception text.
- **False positives and malformed input (both Medium findings).** Ambiguous references are held unchanged, not silently removed. Malformed input is held with content-free diagnostics instead of raising.
- **Validation.** 134/134 offline tests pass in both default Windows encoding and UTF-8 mode. Both validators pass. All 161 historical artifacts are byte-identical. All seven historical prompt exports regenerate with identical content.
- **Limitation.** Screening remains **pattern-based**: these results do not show that every possible secret is detected.

## 1. Source of the review

The review was not attached to the request. Its complete text was read from the local Codex session transcript (`~/.codex/sessions/2026/11/30/`, final message of 30/11/2026 21:59 UTC). It was not copied into the repository; it is referenced as `CODEX-REVIEW-4.2-20261130` in [SOURCE_REFERENCE.md](SOURCE_REFERENCE.md).

## 2. Repository integrity

| Check | Result |
|---|---|
| New safety snapshot (before any edit) | `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.2.1-20261130T2204Z.tar.gz`, SHA-256 `1c090bdd31a9a424cf160a099f6df33f21e67892a0495fe1ba8c01f5899b4b67` (sidecar verified `OK`), plus a 241-file hash list. Caches, `.env` and credential/token-named JSON files excluded |
| Existing snapshot | `MailFlow-pre-phase-4.2-20261130T2126Z.*` preserved unchanged (`2eb47a43…b2cd8cbf2`) |
| Concurrent modification | None found: no repository file newer than the last Phase 4.2 write (21:42 UTC) when work started |
| Incomplete `.git` | Not repaired, initialized or deleted. Same 3 files, timestamps 17:13:14 UTC unchanged; hashes in §8 |
| Three missing benchmark ZIPs | Still absent. No attribution is made; their expected SHA-256 values remain in [PHASE_4_2_COMPLETION_REPORT.md](PHASE_4_2_COMPLETION_REPORT.md) §1 |
| Files changed by 4.2.1 | Only those listed in §7 (full-tree hash comparison against the new snapshot) |

Git recovery is left for separate authorization, as instructed.

## 3. Resolution status of every Codex finding

| Finding (Codex severity) | Before (reproduced) | Status | Correction |
|---|---|---|---|
| **H1** Credential screening: short `api_key`, short Basic and Bearer, HTML-entity French cue, decomposed accents, second short credential | 6/6 probes reached the mocked `/api/chat` request **and** `prompts.jsonl` (route `pass` ×5, `redact` with leftover ×1) | **Corrected, pending review** | Canonicalization + explicit-indicator policy without length thresholds + final outbound scan (§4.1–4.3) |
| **H2** `payload_export.py` rebuilt prompts with its own screening call | Fictional short key present in `prompts.jsonl` | **Corrected, pending review** | Export calls the same `gate_request` as the runner; a record the gate would not send is withheld with content-free diagnostics (§4.4) |
| **M1** Opaque-blob false positives (32-char dossier reference, attachment filename) | Both silently replaced by `[AUTH_REDACTED]` | **Corrected, pending review** | No silent removal: labelled business reference preserved; unlabelled run or filename run held for human review **unchanged**; `_`/`-` no longer join words into one "blob" (§4.5) |
| **M2** Malformed input | `screen_authentication(None/list)` → `AttributeError`; list body → Pydantic `ValidationError` containing the fictional code | **Corrected, pending review** | Screen never raises; malformed message/fields → `review` with content dropped and type-only diagnostics; dataset errors content-free (§4.6) |
| **L1** KB version labels (README, PRD headings 1.1.0 vs resources 1.1.1) | README and PRD said 1.1.0 | **Corrected** | All resources, README and PRD at `1.1.2-draft.1`; checker enforces it (§5) |
| Original 3 — needs vs solutions (partial) | "Summaries" called solutions; MF-030/032 V1-P without distinction | **Corrected, pending review** | EC-05 email summary = *reported requirement*; EC-07 document summary = *capability subject to feasibility*; presentation/implementation/processing policies are proposals; D23, D27, D28, ADR-008 statuses aligned with the PRD (§5) |
| Original 4 — reminder grouping (partial) | Same reference + type + marker sufficed | **Corrected, pending review** | Validated request-instance identity required; amended/complementary quote = new instance; still disabled and counter-neutral (§6) |
| Originals 1, 2, 5, 6, 7 | Resolved per Codex | Unchanged | — |

Status inconsistencies corrected between PRD and the decision register:

- D23 was "Accepted (principle)" while MF-029 is V1-P.
- D28 and ADR-008 were "Accepted (orientation)" while MF-032 depends on unproven feasibility.
- D27 merged the email-summary and document-summary needs.
- D44 is now superseded by D46.

## 4. Implementation

### 4.1 Canonicalization (`security_candidate.canonicalize`)

Each field goes through four steps:

1. HTML references are decoded until stable, for at most 4 rounds; if it is still not stable, the message is held as `nested_encoding`.
2. NFKC normalization is applied (composes decomposed accents, maps full-width forms and NBSP).
3. Invisible characters are removed (U+200B–U+200D, U+2060, U+FEFF, soft hyphen).
4. Detection runs on the canonical text, and **the sanitized output is built from it, so the screened text is the sent text**.

Zero-width characters *inside* a token, bidirectional controls, and runs of 4 or more numeric entities are still held as suspicious before canonicalization.

### 4.2 Fail-closed policy (one screen, five outcomes)

| Situation | Outcome |
|---|---|
| Not a mapping; a screened field not `str`/`None`; internal error | `review`, email emptied, diagnostics such as `body:list` |
| Suspicious format (bidi, zero-width in token, entity run, nested encoding, unterminated key block) | `review`, no inference |
| Explicit indicator followed by `:`, `=` or `=>` (`api_key`, `x-api-key`, `apikey`, `password`, `pwd`, `mdp`, `mot de passe`, `secret`, `client_secret`, `pin`, `token`, `jeton`, `Authorization:`, authentication-code wording, …) | Value redacted **whatever its length**; double-quoted values taken whole |
| Indicator + `est`/`is` + value containing a digit; standalone `Bearer` + token-like value; `Basic` + padded base64; JWT; PEM; sensitive URL parameters | Redacted |
| Anything left after redaction (residual credential syntax, ambiguous `Bearer word`, spaced digits or code candidates in authentication context, sensitive link) | `review` (`incomplete_sanitization`) |
| Long opaque run not labelled as a business reference, or inside a filename | `review` (`opaque_content_unverified`), content unchanged |
| Redaction + business content | `redact` (sent after redaction) |
| Confident authentication-only notification | `bypass` (unchanged rule) |

### 4.3 Final serialized request (`request_gate.gate_request`)

The gate runs in this order:

1. Screen the message.
2. Build the prompt from the sanitized email.
3. Run `scan_outbound_text` on the **exact user text** that is serialized. JSON string escapes are decoded first, so `\n` is read as the model reads it.
4. Check that the system text equals the static template for the variant, so it cannot carry email content.
5. Re-screen the sanitized email; any new redaction or blocking rule holds the message.

All static prompt templates pass the outbound scan; a test pins this. A failure holds the message (`outbound_verification_failed`), and nothing is rerouted.

### 4.4 Runner and export

**Runner (`runner_v2.py`).**
- **Candidate mode:** requests are built only from `gate_request`. The old in-line `ValueError("Authentication secret remains…")` is replaced by a content-free hold.
- **Legacy (non-candidate) modes:** unchanged for valid data, for reproducibility, but malformed input becomes `input_validation_hold` and is not sent.

**Export (`payload_export.py`).** No longer imports the screen or the prompt builder.
- Candidate runs are rebuilt from the gated text.
- Legacy runs are written only if the gate would have sent the raw email unchanged.
- Otherwise the record is `withheld_by_security_gate`, with route, rule names and diagnostics only.

**Single gate.** A test asserts that `runner_v2.gate_request` and `payload_export.gate_request` are the same object.

### 4.5 False positives

- **Opaque-run pattern.** It now requires an unbroken base64-alphabet run; `_` and `-` are separators. `Rapport_expertise_2026-11-30_D700229.pdf` is no longer a "blob".
- **Labelled references.** A run directly after a business label (`Référence dossier :`, `Sinistre n°`, `police`, `contrat`, …) with no credential context is preserved and sent.
- **Credential context.** A run after a credential label is still redacted.

### 4.6 Malformed input

- `Case.email` now accepts any value type, so the gate can hold the message instead of crashing.
- `validate_cases` raises `DatasetValidationError` with location and error type only. It uses `include_input=False`, maps unknown keys to `<unexpected_key>`, and raises `from None`, so neither the message nor the traceback contains values.

## 5. Documentation and normative checks

- **PRD 0.2.2.**
  - §0.1 now carries a "Nature" column and states that the interview is developer-reported, with no transcript.
  - MF-029/030/032/033 notes, §6.6 and §6.7, PRD-D15, and two new §0.4 rows.
- **Decision register.**
  - D23, D26, D27, D28 and D41 revised in place, marked "révisé 4.2.1".
  - D44 superseded.
  - New D46 (single gate, Pending Validation) and D47 (instance identity, Proposed and disabled).
  - A Phase 4.2.1 findings table.
- **ADR.** ADR-008 is now Proposed; the "no financial decision" constraint stays Accepted.
- **Other documents.**
  - README: version line and Phase 4.2.1 pointer.
  - ROADMAP: 4.2.1 row.
  - SOURCE_REFERENCE: review row.
  - Phase 4.2 report: "superseded in part" banner only.
- **`tools/check_docs_consistency.py`** now also enforces:
  - one KB version across the nine resources, the README current-version line and the PRD reference;
  - the last `revision_history` entry equals `schema_version`;
  - the PRD version has a matching revision note;
  - EC-05 is typed as a reported requirement and EC-07 as subject to feasibility;
  - PRD §0 statuses come from the fixed vocabulary;
  - MF-033 requires instance identity;
  - ADR-008, D23 and D28 are Proposed, and D27 mentions feasibility;
  - security decisions D41 and D46 stay *Pending Validation*, never self-approved;
  - D44 is superseded.
- **`tools/validate_knowledge_base.py`** now also enforces that HEUR_REMINDER_GROUPING and `proposed_solution` require instance identity, that no identity method is set before validation, and that fil, dossier and type de demande are listed as insufficient evidence.
- **Mutation check.** Each new invariant was broken in a scratch copy, and the relevant checker failed (§8).

## 6. Reminder grouping (request-instance identity)

**KB 1.1.2 changes.**
- `priority_rules.policy.reminder_grouping.proposed_solution.request_instance_identity`:
  - `required: true`;
  - `validated_method: null`;
  - acceptable identifiers (quote, invoice or request number; explicit reference to the initial message);
  - insufficient evidence: thread, subject, dossier reference, request type, plate, or any combination of these;
  - new-instance indicators: "modifié", "complémentaire", "annule et remplace", different amount or number.
- Edge cases: EDGE-41 (amended quote, same thread and dossier), EDGE-42 (two quotes on one dossier), EDGE-43 (reminder without an identifier).
- Q-28 extended.

**Unchanged constraints.** The 1.1.1 rules are kept as `superseded_*`. HEUR_REMINDER_GROUPING remains `enabled: false`, with `affects_workload_counters` and `affects_priority` both false and no default priority.

## 7. Files

**New (13).**
- Source: `benchmarks/src/mailflow_benchmark/request_gate.py`.
- Tests: `benchmarks/tests/test_phase421_security_corrections.py` (57 tests).
- Tools in `benchmarks/tools/`: `reproduce_phase421_findings.py`, `verify_historical_exports.py`, `compare_screen_versions.py`.
- Evidence in `benchmarks/reports/phase4_2_1/`: `REPRODUCTION_BEFORE/AFTER.json`, `SCREEN_CASES_BEFORE/AFTER.json`, `HISTORICAL_EXPORTS_BEFORE/AFTER.json`, `TEST_RESULTS.md`.
- This report.

**Modified (24).**
- Source: `security_candidate.py`, `runner_v2.py`, `payload_export.py`, `dataset.py`.
- Tests: `test_phase42_security_regression.py` (4 expectation changes, listed in [TEST_RESULTS.md](../benchmarks/reports/phase4_2_1/TEST_RESULTS.md)).
- Knowledge base: the nine resources.
- Tools: `validate_knowledge_base.py`, `check_docs_consistency.py`.
- Docs: `PRD.md`, `DECISION_LOG.md`, `ARCHITECTURE_DECISIONS.md`, `ROADMAP.md`, `SOURCE_REFERENCE.md`, `PHASE_4_2_COMPLETION_REPORT.md` (banner), `VALIDATION_REPORT.txt`, `README.md`.

**Not modified.**
- Frozen and development datasets, historical reports and run artifacts, `prompts.jsonl` files.
- The 19 categories, 83 subcategories and all 22 rule IDs.
- `.git`.
- `benchmarks/tools/phase31_offline.py` and `phase31_artifacts.py`: they still call `screen_authentication`, with the same API, and were **not run**, because they write into `reports/phase3_1`.

## 8. Validation results

| Check | Result |
|---|---|
| Offline suite, Windows default (`cp1252`, `utf8_mode 0`) | **134 passed** (before: 77 passed, with the Codex leaks undetected) |
| Offline suite, UTF-8 mode | **134 passed** |
| New screen-level cases vs pre-4.2.1 screen | 35/39 fail before, 0/39 after |
| Codex probes through runner + export | Before: 6/6 leaked to request and `prompts.jsonl`. After: 0 on requests, `prompts.jsonl`, checkpoint, console, logs |
| KB validator | **PASS, 1,380 checks** (was 1,364); 19 categories / 83 subcategories / 22 rules |
| Documentation consistency | **PASS** |
| Mutation check of new invariants (scratch copies) | Each of 5 mutations detected: grouping identity off (both checkers), stale README version, ADR-008 Accepted, D46 self-approved, EC-07 untyped |
| Historical artifacts | **161/161 SHA-256 match** (`HISTORICAL_ARTIFACT_SHA256.txt`) |
| Historical prompt exports re-generated | Phase 3.1 (3 runs): byte-identical. Phase 3 (4 runs): content-identical; one bypassed record per run differs only in its reason label (`synthetic OTP screen` vs `security_bypass`). This drift reproduces with the pre-4.2 source and predates Phases 4.2 and 4.2.1 |
| `.git` | `description` `85ab6c16…`, `hooks/applypatch-msg.sample` `0223497a…`, `hooks/commit-msg.sample` `e3b0c442…` (empty); unchanged |

## 9. Remaining limitations

- **Pattern-based.** It does not show that unknown secret formats are detected. Known gaps:
  - Cyrillic or other homoglyphs in keywords;
  - keys split across lines;
  - unlabelled short secrets (`PIN 1234` without separator, a bare `code est 482913` without an authentication cue);
  - secrets inside URL paths without a reset or authentication context;
  - short base64 blobs;
  - quoted-printable or percent-encoded text outside URLs.
- **Conservative false positives.**
  - Prose after `mot de passe :` is removed.
  - Any text after an authentication cue and `:` is removed.
  - A dossier number near an authentication code holds the whole message.
  - Generated filenames containing a 32+ character unbroken mixed run are held.
  - A standalone `Bearer` followed by a word is held.
  - Phone numbers near an authentication cue are held.

  Rates on real mail are **unmeasured**: no real data was used.
- **Candidate mode only.** The gate applies in `candidate_phase31` runs. Legacy benchmark modes still send raw synthetic text at run time; only their export is gated, which keeps historical reproducibility. This is a benchmark candidate, not a production security layer.
- **Workspace Studio.** Gemini reads raw mail before MailFlow, so this gate cannot protect that path (ADR-003).
- **Attachments.** Only attachment *names* are screened; no attachment content was processed.
- **Out of scope here.** Model outputs and summaries are not screened in this phase.

## 10. Unresolved decisions (for the owner or Codex)

1. Whether the conservative false positives in §9 are acceptable before any real-mail pilot, and how to measure them (needs Q-32 authorization).
2. Whether legacy benchmark modes should also be gated at run time (would change historical reproducibility).
3. The request-instance identification method for reminder grouping (Q-28, workshop with the employee).
4. Git recovery and the three missing archives (separate authorization).

## 11. Reproduction instructions for Codex

All commands are run from the repository root in Git Bash, offline. Set `export PYTHONDONTWRITEBYTECODE=1` first.

| Purpose | Command |
|---|---|
| Tests, Windows default encoding | `env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider` |
| Tests, UTF-8 mode | `PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider` |
| Codex probes, after the fixes | `python -X utf8 benchmarks/tools/reproduce_phase421_findings.py` |
| Codex probes, before the fixes | Extract `MailFlow/benchmarks/src` and `MailFlow/knowledge-base` from `MailFlow-pre-phase-4.2.1-20261130T2204Z.tar.gz` into an empty folder, then run the same command with `--src <folder>/MailFlow/benchmarks/src` |
| Screen cases, before and after | `python -X utf8 benchmarks/tools/compare_screen_versions.py <path to security_candidate.py>`. Pre-4.2.1 file SHA-256: `2a5db28f…a56bb1e` |
| Historical exports | `python -X utf8 benchmarks/tools/verify_historical_exports.py` |
| Knowledge-base validator | `python -X utf8 tools/validate_knowledge_base.py` |
| Documentation checks | `python -X utf8 tools/check_docs_consistency.py` |
| Historical artifact hashes | `sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH` |
| Snapshot sidecar | `cd ~/MailFlow-safety-snapshots && sha256sum -c MailFlow-pre-phase-4.2.1-20261130T2204Z.tar.gz.sha256` |

Suggested adversarial review: try further fictional credential shapes against `gate_request(Catalog(), email, "simplified_schema", "chat")`, and inspect `gated.user`. That is the exact text serialized into the model request.
