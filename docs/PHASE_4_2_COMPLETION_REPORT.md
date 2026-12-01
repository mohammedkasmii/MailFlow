# Phase 4.2 completion report — corrective work and offline security validation

> **Superseded in part by Phase 4.2.1 (30/11/2026).** Codex's independent review of this phase reproduced six further fictional credential leaks through the runner and into `prompts.jsonl`, two opaque-blob false positives and two malformed-input failures in the screen described below, and found findings 3 and 4 only partially resolved. Statements here that the hardened screen prevents leaks apply only to the 40 cases tested in Phase 4.2. See [PHASE_4_2_1_COMPLETION_REPORT.md](PHASE_4_2_1_COMPLETION_REPORT.md). The rest of this report is kept unchanged as the record of Phase 4.2.

**Date:** 30 November 2026 · **KB:** 1.1.1-draft.1 · **PRD:** 0.2.1 · **Status:** submitted for independent Codex review. This report does not approve its own work or authorize Phase 4.3.

**Bottom line:** all seven Codex findings are addressed. The extended security suite exposed **14 cases where a fictional secret reached the model payload** in the previous candidate screen; the screen was hardened and all 77 offline tests now pass in both default Windows encoding and UTF-8 mode. All 161 historical artifacts are byte-identical to the pre-edit snapshot.

**Important limitation of this report:** the Codex review document itself was **not attached** and could not be found on disk. The seven findings were implemented exactly as summarised in the Phase 4.2 instructions. Codex should check that nothing in the full review was missed.

---

## 1. Repository integrity investigation

### Findings

| Item | Evidence | Conclusion |
|---|---|---|
| Last write by my Phase 4.0–4.1 session | `docs/PHASE_4_0_4_1_COMPLETION_REPORT.md` at 17:05:24 UTC; final read-only checks ~17:06 | — |
| Incomplete `.git` | Created 17:13:14: `description` + `hooks/applypatch-msg.sample` + `hooks/commit-msg.sample` (0 bytes). No `HEAD`, `objects`, `refs`, `config`; `git status` fails | An interrupted `git init`, about 8 minutes after my last write |
| Three missing archives | `MailFlow-Benchmark-Review.zip`, `MailFlow-Phase3-Review.zip`, `MailFlow-Phase3.1-Review.zip` present at the start of Phase 4.0; repo root mtime 17:14:01; not on Desktop or Downloads; **Recycle Bin empty** | Deleted permanently at about 17:14; not recoverable locally |
| Codex handoff | `Downloads/MailFlow_Codex_Handoff.md` written 17:08:20 | Codex review started after my session ended |
| Running processes | Codex exec-server (since 20:01) and two Codex sandbox workers (since 21:01) still running; Python processes were a Claude plugin hook installing into `~/.claude` | Codex app open; working directory not visible |
| Concurrent modification | Full SHA-256 + mtime snapshots at 21:25:40, 21:26:02, 21:26:49 identical; no repo entry newer than 17:14:01 | **No concurrent writer detected**; proceeded |

### Did my previous work cause these changes?

**No, based on the evidence available.** My Phase 4.0–4.1 commands never ran `git`, never deleted or moved the archives (the only archive access was a read-only listing of the Phase 3.1 ZIP), and my only `rm -rf` targeted a folder in my session scratch directory. Both changes happened 8–9 minutes after my last write, after the Codex handoff was written. I cannot prove which process made them; the timeline is consistent with the Codex review session. I did not recreate, reinitialize or delete `.git`.

### Recovery information for the missing archives

The Master Project Report records their SHA-256 values. If you restore them from your own copies, they can be verified:

| Archive | Recorded SHA-256 |
|---|---|
| MailFlow-Benchmark-Review.zip | `2d76db05b4595167b72c0a6c3a3164a35906f91dc785965148ee3395b4ed0aeb` |
| MailFlow-Phase3-Review.zip | `f271819cfe20aa5afc3b5c439b10574a14008091e3ca856ebe966e4362070831` (also in `CANDIDATE_CONFIGURATION_MANIFEST.json`) |
| MailFlow-Phase3.1-Review.zip | `d6351cd07e46a091ca1b2f6a0ffae30c4d6cd65a51a1a8e9f9a15c8cec9f18b4` |

The unpacked contents are still in the repository and verified (section 6).

### Safety snapshot

`C:\Users\hp\MailFlow-safety-snapshots\` (outside the repository):

- `MailFlow-pre-phase-4.2-20261130T2126Z.tar.gz` — 273 entries; excludes `.pytest_cache`, `__pycache__`, `.venv`, `.env*`, `credentials*`, `token*.json`, `secrets/`. A scan found no credential-pattern files in the repository.
- `…tar.gz.sha256` — archive checksum.
- `…file-sha256.txt` — per-file SHA-256 of the pre-edit tree.

---

## 2. Files

**Created (5)**

| File | Purpose |
|---|---|
| `benchmarks/tests/test_phase42_security_regression.py` | 40 new regression tests |
| `benchmarks/reports/phase4_2/TEST_RESULTS.md` | Before/after test evidence and reproduction steps |
| `benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt` | 161 historical artifact hashes |
| `tools/check_docs_consistency.py` | Offline documentation consistency checks |
| `docs/PHASE_4_2_COMPLETION_REPORT.md` | This report |

**Modified (25)**

| Area | Files |
|---|---|
| Security code and tests | `benchmarks/src/mailflow_benchmark/security_candidate.py`, `benchmarks/tests/test_phase31_security_review.py` |
| Knowledge base (1.1.0 → 1.1.1-draft.1) | all 9 `knowledge-base/*.json` (content changes in taxonomy, priority_rules, classification_rules, edge_cases, open_questions; version alignment only in the other 4) |
| Validator | `tools/validate_knowledge_base.py` |
| Documentation | `README.md`, `docs/PRD.md`, `docs/ARCHITECTURE_DECISIONS.md`, `docs/DECISION_LOG.md`, `docs/BUSINESS_CONTEXT.md`, `docs/GOOGLE_ECOSYSTEM_AUDIT_20261130.md`, `docs/ROADMAP.md`, `docs/BENCHMARK_PLAN_PHASE_4_5.md`, `docs/SOURCE_REFERENCE.md`, `docs/VALIDATION_REPORT.txt`, `docs/PHASE_4_0_4_1_COMPLETION_REPORT.md` (errata banner only) |
| Studio PoC report | `benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md`, `observations.json` |

No file outside this list differs from the pre-edit snapshot (verified by full-tree hash comparison). `.git` was not touched.

---

## 3. Corrections for the seven Codex findings

| # | Severity | Finding | Correction | Where |
|---|---|---|---|---|
| 1 | High | Cloud-first marked Accepted | ADR-002 and D31 → **Proposed / Pending Validation**, previous status kept visible. ADR-001 (no shared GPU) stays **Accepted** as an independent constraint; added as NF-12 in the PRD contract. README, BUSINESS_CONTEXT, PRD §10 reworded | ARCHITECTURE_DECISIONS, DECISION_LOG, PRD §0/§10/§16, README, BUSINESS_CONTEXT |
| 2 | High | Facts → Python priority overclaimed | ADR-006 and D35 → **Proposed design principle**. Corrected the evidence statement: no benchmark tested the full architecture; Phase 2–3 measured a guard rule added on top of a model-chosen priority, written after inspecting DEV-009 (in-sample); Phase 3.1 2/4 manipulations; Studio W2 had no policy applied. Added `evidence_status` to `priority_rules.json` | ARCHITECTURE_DECISIONS, DECISION_LOG, priority_rules.json, PRD, BUSINESS_CONTEXT, Studio report |
| 3 | Medium | Confirmed needs mixed with proposed solutions | PRD §0.1 lists 10 employee-confirmed **needs** (EC-01…EC-10) without solutions; every solution requirement (MF-027…033) re-labelled M/P or S/P with the EC it answers. KB: `need_vs_solution` on focus views; reminder grouping split into `employee_confirmed_need` / `proposed_solution`. D21, D26, D27 split need vs solution | PRD §0, §8; taxonomy.json; priority_rules.json; DECISION_LOG |
| 4 | Medium | HEUR_REMINDER_GROUPING too weak | Same thread explicitly insufficient; requires same dossier reference **and** same request type in current text plus a reminder marker; stale subjects, changed requests and multiple dossiers keep messages separate; ambiguous → separate. Default P2 **removed** (status recorded). `enabled: false`, `affects_workload_counters: false`, `affects_priority: false`. Counting rule now counts every email until grouping is validated. EDGE-30 revised; EDGE-38/39/40 added. **Validator now fails** if any `enabled`/`affects_*` flag is true or the rule regains a default priority | classification_rules.json, priority_rules.json, taxonomy.json, edge_cases.json, validator, PRD §6.5/§6.7/MF-028/MF-033 |
| 5 | Medium | No single authoritative V1 contract | New PRD **§0 "Contrat d'exigences V1 faisant foi"**: precedence rule, one table covering all 35 MF requirements + NF-01…13 with V1 / V1-P / V1.1 / EXCLU / OUVERT, and §0.4 listing every superseded historical passage (MF-018/019 → V1.1, single release gate, v0.1.0 AI paragraph, navigation, labels, "Traité" wording, old grouping rules) | PRD §0 |
| 6 | Medium | Studio claims overstated | Only **Gmail → Gemini → Sheets** tested; webhook delivery, message-ID compatibility, secure ingress and quotas marked unverified everywhere. Added an **all-message outcome ledger** (6 reported messages, including the blocked one); W2 coverage 4/5 classified, 1/5 security-blocked, 0/5 operational failures observed (not measured) reported separately; quality metrics explicitly scoped to the 4 classified. Benchmark plan now requires the same ledger | Studio report §0, observations.json, ADR-003, D32, Google audit, benchmark plan |
| 7 | Medium | Windows encoding defects | Four `read_text()` calls in `test_phase31_security_review.py` now use `encoding="utf-8"`. All writers in `benchmarks/src`, `benchmarks/tools` and `tools` already passed `encoding="utf-8"` (checked) | test_phase31_security_review.py |

---

## 4. New regression tests (fictional data only)

File: `benchmarks/tests/test_phase42_security_regression.py` — 40 tests. All addresses use `.invalid`; every code, token and key is invented. A secret value is never reused as a legitimate business value (an early collision in my own fixture was found and fixed).

| Requested area | Tests |
|---|---|
| Multiple OTP codes | `multi_otp_list` (plural cue, 3 codes), `multi_otp_two_cues`, `multiline_codes` |
| Secrets in subjects | `subject_secret_fr`, `subject_secret_en` |
| Secrets in quoted replies | `quoted_secret` |
| Mixed authentication + business | all redact cases assert the business text survives |
| French and English wording | `fr_otp_usage_unique`, `fr_code_validation`, `en_one_time_password`, `subject_secret_en` |
| Bearer / credential representations | `bearer_lower_case`, `jwt_labelled`, `jwt_unlabelled`, `access_token_url`, `access_token_kv`, `api_key_kv`, `basic_auth` |
| Multiline secrets | `bearer_wrapped`, `pem_block`, `multiline_codes`, `unterminated_pem` |
| Dossier references resembling codes | `dossier_refs` (claim, MCMA/Atlanta-style refs, plate), `code_client`, `rapport_verification`, `plate_attachment` |
| False-positive redaction | 9 pass-through cases must be returned unchanged (postal code, paint code, "mot de passe" prose, English "Basic", social-security wording…) |
| Unsupported / suspicious formats | `otp_spaced_digits`, `otp_zero_width`, `otp_html_entities`, `bidi_override`, `bytes_field`, `list_field`, `otp_fullwidth`, `base64_blob`, None fields, extra fields |
| End to end | One run through the real runner with a mocked Ollama transport: asserts no secret in outbound requests, run result, checkpoint, exported payloads, stdout/stderr or logs; review-held messages produce **no** request; exported payloads equal what was sent; business text present |

Every redact case also asserts that a second screening pass finds nothing (the runner's own guard).

### Screen changes (`security_candidate.py`)

| Change | Effect |
|---|---|
| Auth cues: plural `codes`, `code de validation`, `mot de passe à usage unique / temporaire` | Closes 3 French leaks |
| Credential syntaxes redacted regardless of wording: `*_token=`, `api_key`/`secret`/`password` values, `Authorization: Basic`, JWT, PEM blocks, sensitive URL parameters (`access_token`, `id_token`, `key`, `sig`…), long opaque base64 runs | Closes 8 leaks |
| Wrapped Bearer continuation line (token-like only) | Closes the multiline leak |
| Fail closed to `review` (no inference): non-string field values, bidi control characters, zero-width characters inside alphanumeric runs, ≥4 numeric HTML entities, unterminated key blocks | Unsupported or obfuscated input is never guessed at |
| `None` → empty string | Removes the literal "None" from prompts |

No fallback was added: a `review` route still produces no model request, and nothing re-routes a held message to another provider.

---

## 5. Before and after

| Run | Default Windows (cp1252) | UTF-8 mode |
|---|---|---|
| Before: 37 existing tests | 35 passed, 2 failed (encoding) | 37 passed |
| Before: 40 new tests vs pre-fix screen | 20 failed, 20 passed (14 real leaks) | — |
| After: 77 tests | **77 passed** | **77 passed** |

Details and exact commands: [benchmarks/reports/phase4_2/TEST_RESULTS.md](../benchmarks/reports/phase4_2/TEST_RESULTS.md).

---

## 6. Historical artifact and dataset integrity

| Check | Result |
|---|---|
| Frozen and development datasets vs hashes recorded in `phase3_1/CANDIDATE_CONFIGURATION_MANIFEST.json` (`synthetic_emails.json`, `development_challenge.json`, `phase31_synthetic.json`, `email_test_dataset.json`, `candidate_rules.json`) | All **MATCH** |
| Phase 3.1 `run.json` (original, challenge, synthetic) vs recorded `run_sha256` | All **MATCH** |
| Pre-4.1 backup of the 9 KB files and the PRD vs recorded hashes | All **MATCH** (current versions differ only by documented Phase 4.1/4.2 edits) |
| Gemini originals J1–J5 vs manifest | **MATCH** (validator `source_hashes`: 5) |
| 161 historical files vs pre-edit snapshot | All byte-identical; manifest in `benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt` |
| `MailFlow-Phase3-Review.zip` | **Missing** (deleted before this phase) |
| Canonical KB | 19 categories, 83 subcategories, all 21 original rule IDs present (22 rules incl. HEUR_REMINDER_GROUPING) |
| KB validator | **PASS** — 1,364 checks (full); PASS (core-only) |
| Docs consistency (`tools/check_docs_consistency.py`) | **PASS** |

---

## 7. Remaining security limitations

- **Regression tests are not a guarantee.** They cover known, fictional patterns only. Novel token formats, other languages, unusual encodings, images, and attachment **contents** (only names are screened) can still evade the screen.
- **Over-redaction / review load.** A dossier number inside an authentication context sends the whole message to review (`dossier_near_auth`). Long opaque runs (e.g., some file IDs in URLs) are redacted. Zero-width characters inside words trigger review. Real review rates are unknown until real data.
- **Heuristic credential patterns.** `password: <value>` or `secret: <value>` with 8+ characters is redacted even if it is not a credential; a credential shorter than 8 characters, or written without a key, is not caught.
- **Spaced or entity-encoded codes** are not redacted; they are held only because an auth cue is present. Without a cue they pass.
- **This is the benchmark candidate screen**, not production code. The production screen must be re-implemented and re-tested in Phase 6 against the same suite plus real-world samples.
- **Workspace Studio cannot use this screen**: with the observed Gmail trigger, Gemini sees raw content before MailFlow (Q-39).
- An independent human security review is still required before any real email is processed (Q-43).

## 8. Unresolved architecture decisions

| Decision | Status |
|---|---|
| Cloud-first orientation (ADR-002) | Proposed / Pending Validation |
| Provider: Studio (ADR-003) / Vertex direct (ADR-004) / hybrid (ADR-005) | Proposed / Pending Validation; hybrid blocked by Q-39 |
| Facts → Python priority (ADR-006) | Proposed design principle, unvalidated |
| Reminder grouping | Disabled; rules need employee validation (Q-28) |
| Priority floors | Disabled; Q-26, Q-27 |
| Label writes | V1.1 after Gate B |
| Statistics page (MF-021) | Open |

Not addressed in 4.2 (out of scope): evidence validator with controlled typographic normalisation (moved to a later phase in the roadmap); real-data authorizations (Q-32 to Q-35).

---

## 9. Instructions for Codex to reproduce

From `C:\Users\hp\Desktop\MailFlow` in Git Bash:

```bash
# 1. Knowledge base structure (expect PASS, 1364 checks)
python -X utf8 tools/validate_knowledge_base.py
python -X utf8 tools/validate_knowledge_base.py --core-only

# 2. Documentation consistency (expect PASS)
python -X utf8 tools/check_docs_consistency.py

# 3. Tests, default Windows encoding and UTF-8 (expect 77 passed each)
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src PYTHONDONTWRITEBYTECODE=1 python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src PYTHONDONTWRITEBYTECODE=1 python -m pytest benchmarks/tests -q -p no:cacheprovider

# 4. Historical artifacts (expect ALL-MATCH)
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH

# 5. Snapshot integrity
cd /c/Users/hp/MailFlow-safety-snapshots && sha256sum -c MailFlow-pre-phase-4.2-20261130T2126Z.tar.gz.sha256
```

On this machine, a shell hook requires `uv run --no-project --offline python …` for script execution; the commands are otherwise identical. pytest 9.1.1, pydantic 2.13.4 and httpx 0.28.1 were already installed; nothing was installed in this phase.

Suggested review focus: (1) whether the new redaction patterns introduce unacceptable false positives for agency mail; (2) whether fail-closed `review` routes are acceptable for review load; (3) PRD §0 completeness against the full Codex review; (4) whether any statement still presents a proposal as decided.

## 10. Restrictions respected

No production server access, no live inference, no paid API, no Gmail, no Workspace Studio changes, no GPU, no production application code, no Git commit or push, no `.git` changes, no frozen dataset modification, no Phase 4.3 work.
