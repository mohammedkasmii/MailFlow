# Phase 4.2.2 closure report — corrections after Codex's Phase 4.2.2 review

**Date:** 30 November 2026 · **Status:** submitted for independent Codex review; not self-approved. Scope was limited to the two confirmed findings and the report-count errors. No broader security refactoring was done.

**Bottom line.** Both findings were reproduced on the unmodified code with fictional data and are now corrected.

- **Control characters (High).** Codex's two cases (`api_key\u0000=abc123` and `api_key\u0008=abc456`), plus 10 variants, are now held before any prompt is built. They send nothing to the provider and appear in no export.
- **Registry scope (Low).** A broadened registry scope or a duplicate digest is now refused at load time.
- **Validation.** 198/198 offline tests pass in default Windows encoding and in UTF-8 mode. All 161 historical artifacts are unchanged, and all 7 historical exports regenerate as before.
- **Limitation.** Screening remains pattern-based.

## Findings: before → after

Evidence: `benchmarks/reports/phase4_2_2_closure/REPRODUCTION_BEFORE.json` and `REPRODUCTION_AFTER.json`, from `benchmarks/tools/reproduce_phase422_closure.py`.

| Probe | Before | After |
|---|---|---|
| Codex: `api_key\u0000=abc123` through candidate runner + export | `valid`, route `pass`; value in mocked HTTP body **and** `prompts.jsonl` | `security_review`; value on neither surface |
| Codex: `api_key\u0008=abc456` | Same leak | Held; no leak |
| `\x1b` (ESC), `\u007f` (DEL), raw NUL | Same leak (route `pass`) | Held; no leak |
| `\u0085` (C1 control) | Already redacted (regex `\s` matched it) | Held |
| Tab and newline in a normal message | Sent | Still sent unchanged (formatting preserved) |
| Registry entry widened to a new entry point, digest set unchanged (Codex's case) | Accepted by the loader | `RegistryError` (scope not in `REVIEWED_SCOPES`) |
| Duplicate digest entry | Accepted | `RegistryError` |

### Correction 1: decoded control characters (`security_candidate.py`)

- **What is held.** After HTML and literal-escape decoding, any of the following holds the message (`control_characters`, a blocking rule):
  - a C0 control other than tab, line feed and carriage return;
  - DEL;
  - a C1 control;
  - a U+FFFD that appears only after decoding (for example `&#0;`).
- **Where it applies.** The same check runs in `scan_outbound_text` on the serialized request, so it covers inference requests and prompt exports through the shared gate. Held messages make no provider request and are exported only as content-free `security_review` records.

### Correction 2: registry scope (`synthetic_boundary.py`, `synthetic_dataset_registry.json`)

- **Pinned scope.** Every authorized `(digest, dataset kind, entry point)` combination is listed in `REVIEWED_SCOPES` (6 combinations).
- **Load-time refusals.** `SyntheticRegistry.load()` refuses any scope outside that list and any duplicate digest.
- **Test pin.** The test pins the same 6 tuples (`PINNED_REGISTRY_SCOPES`). Widening a registration therefore needs three agreeing, human-reviewed edits: the registry file, `REVIEWED_SCOPES` and the test.
- **Provenance not verified.** Each registry entry now carries a `provenance_review` note; all stay `NOT_VERIFIED` / `PENDING_CODEX_REVIEW`.
  - Copies of `generate_dataset.py` and `generate_challenge.py`, run in an empty scratch folder, reproduce the two datasets byte for byte. That shows the files are the generators' output, not that every literal string in the generators is fictional.
  - `phase31_synthetic.json` has no generator.

### Correction 3: report counts

[PHASE_4_2_2_COMPLETION_REPORT.md](PHASE_4_2_2_COMPLETION_REPORT.md) and `benchmarks/reports/phase4_2_2/TEST_RESULTS.md` now state **seven** (not eight) fixture call sites and **nine** (not eight) added files. Each correction is marked in place.

## Changed files (Part A)

**New.**
- `benchmarks/tests/test_phase422_closure.py` (21 tests)
- `benchmarks/tools/reproduce_phase422_closure.py`
- `benchmarks/reports/phase4_2_2_closure/`: `REPRODUCTION_BEFORE.json`, `REPRODUCTION_AFTER.json`, `HISTORICAL_EXPORTS_AFTER.json`
- [PRODUCTION_SECURITY_REQUIREMENTS.md](PRODUCTION_SECURITY_REQUIREMENTS.md)
- this report

**Modified.**
- Source: `security_candidate.py`, `synthetic_boundary.py`, `synthetic_dataset_registry.json`
- Tests: `test_phase422_corrections.py`, where the pinned digest set became the pinned scope set and the assertions are strengthened, not relaxed
- Phase 4.2.2 records: `PHASE_4_2_2_COMPLETION_REPORT.md` (banner and counts), `phase4_2_2/TEST_RESULTS.md` (count)
- Shared with Phase 4.3: `README.md`, `DECISION_LOG.md` (closure table; D46 and D48 stay *Pending Validation*), `ROADMAP.md`, `SOURCE_REFERENCE.md`

**Test expectations.** No existing assertion was weakened. The registry test now also asserts `registry.scopes() == PINNED_REGISTRY_SCOPES == REVIEWED_SCOPES`.

## Validation

| Check | Result |
|---|---|
| Suite, Windows default (`cp1252`, `utf8_mode 0`) | **198 passed** (177 + 21 new) |
| Suite, UTF-8 mode | **198 passed** |
| KB validator | PASS, 1,380 checks |
| Docs consistency | PASS (after the report links existed) |
| Historical artifacts | 161/161 SHA-256 match |
| Historical exports regenerated | Phase 3.1 ×3 byte-identical; Phase 3 ×4 content-identical; 0 withheld |
| Pre-existing reason-label drift (reported separately) | One bypassed record per Phase 3 run (`"synthetic OTP screen"` vs `"security_bypass"`); no content; predates Phase 4.2 |
| Frozen datasets / `.git` | Unchanged (dataset digests `248715…`, `e799aa…`, `1b4e4d…`; `.git` 3 files unchanged) |

## Remaining production security requirements

These are recorded separately in [PRODUCTION_SECURITY_REQUIREMENTS.md](PRODUCTION_SECURITY_REQUIREMENTS.md) (PSR-01 to PSR-15). The gate is benchmark tooling. Real e-mails and attachments remain **NO GO** per the Codex review.

## For Codex to review

1. Whether holding every non-tab/LF/CR control, and U+FFFD produced by decoding, is the right boundary.
2. The three-place registry approval mechanism.
3. The provenance notes, which do not claim verification.
