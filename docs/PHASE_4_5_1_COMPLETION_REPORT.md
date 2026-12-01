# Phase 4.5.1 — live experiment readiness: completion report

**Date:** 1 December 2026 · **Status:** offline work complete; submitted for independent Codex review; **not self-approved**.

**What was not done.**
- No live inference, paid call, API key creation or billing activation.
- No Gmail, Workspace Studio or production access, and no GPU use.
- No change to historical artifacts or the frozen datasets.
- No Git operation.
- The new datasets are **not registered**.

Codex must independently approve the dataset and the corrected execution boundaries. **Neither agent authorises live expenditure.**

**Safety snapshot (before any edit):** `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.5.1-20261201T0104Z.tar.gz` (SHA-256 `74ac0884…f9b2`).

## 1. Codex findings → corrections

| Codex finding (Phase 4.5 review) | Correction | Tests |
|---|---|---|
| **High — the spend ceiling failed open.** 0 meant unlimited; the check ran after the call; missing usage was priced at 0; there was no shared cap | New `gemini/budget.py`. A `LiveAuthorization` refuses 0, negative, NaN, infinite or missing ceilings. One `ExperimentBudget` is shared by every configuration, retry and escalation. The **worst-case cost is reserved before every attempt**; unbounded requests are refused. The reservation is **retained** on timeout, transport error, 4xx/5xx or missing/partial usage, and reconciled only with reliable usage. A hash-chained, content-free ledger is replayed at restart. Thread lock plus process lock file. The budget halts if a bound assumption fails. `max_spend_usd` was removed from the configurations | Zero cap (9 values), incomplete authorisation (8), missing usage, partial usage, timeout, transport, 500, 400, reconciliation, insufficient budget (no request sent), multiple configurations sharing one budget, retry accounting (3 attempts → 3 reservations), retry refused by budget, bound-violation halt, restart and crash, ceiling change, ledger tampering, second process, content-free ledger, 20-thread concurrency |
| **High — `run_benchmark` accepted arbitrary cases with a live client** | New `gemini/execution.py`. `VerifiedDataset` is created only by `verify_dataset`: registered digest, kind and scope (Phase 4.2.2 registry unchanged), parsed from the same bytes, frozen as canonical JSON and re-checked on each use. `LiveGrant` is created only by `authorise_live`, which refuses test-fixture datasets, pending-review datasets, a digest mismatch, unallowed models (escalation included) and a mismatched budget. A live client **requires** a `LiveGrant`; `allow_live` was removed. A live client refuses calls without the granted budget hook. `run_benchmark` refuses lists, fixture datasets, other digests or a missing budget with a live client. Arbitrary lists still work with a mock transport | Tests on the real entry point with a live-mode client whose HTTP layer is patched to a mock: list refused, missing budget refused, fixture refused, unhooked call refused, **0 requests** before the valid path; forged or mutated `VerifiedDataset` refused; `allow_live=True` → `TypeError`; no HTTP client is created when refused |
| Medium — schema compatibility unproved | Stage 1 smoke test with 10 checks. Stop-and-record on rejection. Simplification strategy prepared, **not applied** | Mocked smoke: all checks pass; HTTP 400 → 1 request, stop, no retry, no second request |
| Medium — 40-case set not authored | EVAL2: 40 cases plus 3 separate security-held cases, `PENDING_CODEX_REVIEW` | 40 parametrised contract + screening tests; allocation, coverage, independence and confidentiality tests |

The Phase 4.2.2 protections are preserved:
- `REVIEWED_SCOPES` is unchanged (6 tuples, no `gemini_harness` scope).
- The registry file is unchanged.
- A test checks that none of the three new files is registered.

## 2. Deliverables

| Deliverable | Location |
|---|---|
| Budget reservation and reconciliation specification | [BUDGET_RESERVATION_SPEC.md](BUDGET_RESERVATION_SPEC.md) |
| Staged plan (Stages 1–4, schema-simplification strategy) | [PHASE_4_5_STAGED_PLAN.md](PHASE_4_5_STAGED_PLAN.md). The old plan's §7 and `first_live_experiment.json` are marked superseded |
| Dataset (40 cases) | `benchmarks/data/phase4_5_1/eval2_facts_dataset.json` (SHA-256 `7d9a4244…9719`) |
| Security-held cases (separate) | `benchmarks/data/phase4_5_1/eval2_security_held.json` (`beb0b3c7…e0e3`) |
| Smoke case | `benchmarks/data/phase4_5_1/smoke_case.json` (`81fa74c3…ac4`) |
| Labelling guide | [EVAL2_LABELLING_GUIDE.md](EVAL2_LABELLING_GUIDE.md), including the judgement calls to review (§5) |
| Smoke configuration | `benchmarks/prompts/phase4_5/experiments/stage1_smoke.json` |
| Stage 2 configuration | `benchmarks/prompts/phase4_5/experiments/stage2_paired.json` |
| Smoke runner (mock only) | `benchmarks/tools/run_gemini_smoke.py` → `benchmarks/reports/phase4_5_1/SMOKE_MOCK_REPORT.json` |
| Stage cost planner | `benchmarks/tools/plan_stage_budgets.py` → `benchmarks/reports/phase4_5_1/STAGED_BUDGET.{md,json}` |
| Stage 4 simulator | `harness.simulate_escalation`: runtime signals of the primary output only; no labels, no requests |
| Tests | `benchmarks/tests/test_phase451_budget_boundary.py` (85). Two Phase 4.5 tests were updated to the new budget model |

## 3. Staged costs (application-side figures, not Google's invoice)

| Stage | Requests | Estimated | Worst-case reserved | Note |
|---|---|---|---|---|
| 1 smoke | 2 | $0.026 | **$0.182** | Fits the $0.25 ceiling at once |
| 2 paired A/B | 80 | $1.02 | **$7.29** | No automatic retries; ceiling decided by the owner |
| 3 (conditional, per Flash-Lite arm) | 40 | $0.11 minimal / $0.49 complete | $1.11 / $2.66 | Only if Stage 2 justifies it |
| 4 escalation simulation | 0 | 0 | 0 | Offline |

**Why the gap.**
- The worst case is about 7× the estimate because the reservation uses:
  - UTF-8 bytes;
  - 3 × the schema bytes;
  - the highest price of any period (Flash doubles on 1 January 2027);
  - the full 4,096 output tokens.
- Stage 1 measures whether the bound holds, which could justify a reviewed tightening.

For comparison, the superseded proposal was 240 calls, about $2.9 estimated, against Codex's worst case of $18.35.

## 4. EVAL2 dataset summary

**Allocation.**

| Area | Cases |
|---|---|
| Devis | 10 |
| Arrêt de valeur | 6 |
| Accord irrévocable | 6 |
| Expertise | 4 |
| Facture | 4 |
| Reminder / ambiguous | 4 |
| Informational / acknowledgment | 3 |
| Automatic notification | 3 |

**Coverage.**
- Action is true in 28 cases, false in 8 and null in 4.
- Urgent cases (3), relative deadlines, missing attachments (2), filename-only cases (3), multiple requests and dossiers.
- Amended devis and corrected invoice, urgency only in quoted history, misleading subjects (4).
- Legitimate automated notifications (3), injection (1), conflicting information (2).

**Each case has:**
- a full expected output that passes the shared contract and the JSON Schema;
- passage through MailFlow screening unchanged (status PASS, nothing redacted);
- a four-part French rationale.

**Independence and privacy checks.**
- No subject or body repeats a frozen or Studio example.
- Senders use `exemple.invalid` only.
- The confidential-term redactor finds nothing.

**Security-held cases.** All 3 are held by the real `gate`, so no request is made.

**Reviewer attention.** The guide's §5 lists 7 labelling judgement calls (for example, document analysis needed for every devis or invoice with a PDF). They change the expected scores and should be confirmed before registration.

## 5. Validation

| Check | Result |
|---|---|
| Offline suite, Windows default encoding | **342 passed** (257 previous + 85 new) |
| Offline suite, UTF-8 mode | **342 passed** |
| New spending and boundary tests | Included above, all pass |
| Mocked smoke test (`run_gemini_smoke.py --mock`) | 2 requests, 10/10 checks each, $0.0169 charged on a $0.25 ceiling (mock usage) |
| KB validator | PASS (KB unchanged) |
| Docs consistency | PASS (53 docs, including this report) |
| Studio package | `--check` REPRODUCIBLE; 58/58 PASS |
| Prompt variants | `--check` REPRODUCIBLE (hash seeds 0 and 12345 as well) |
| Generated Phase 4.5.1 reports | Byte-identical on re-run |
| Historical artifacts | `HISTORICAL_ARTIFACT_SHA256.txt`: all match |
| Historical prompt exports | 7/7. The pre-existing Phase 3 label drift is unchanged; no other difference |
| Frozen datasets | `248715…`, `e799aa…`, `1b4e4d…` unchanged |
| `.git` | Unchanged (3 files) |

**Not verified (cannot be offline):**
- Google's acceptance of the request or schema;
- real usage fields;
- whether thinking counts toward `max_output_tokens`;
- real token counts against the byte bound;
- actual invoices.

Stage 1 exists to measure these.

## 6. Limits and open decisions

1. Application-side budget only. It cannot see Google's invoice, cancel a request already sent, or detect deletion or tail truncation of the ledger. Google-side billing alerts remain a decision (Q-33).
2. The bound assumptions (bytes ≥ tokens, 3 × schema, thinking within `max_output_tokens`) are unverified until Stage 1. A violation halts the budget.
3. Reconciliation uses the highest price effective within one day of the settlement date. Google's billing day boundary is not documented in the research.
4. EVAL2 labels are one author's labels against a proposed taxonomy mapping (Q-27). The 40 cases give direction only.
5. Stage 2's ceiling ($7.30 or more under the current bound) is an owner decision. Retries are off.
6. Not done in this phase: registering any dataset, changing `DECISION_LOG.md` (a package source), or any live mode in the smoke runner.

## 7. Reproduce (repository root, offline)

```bash
export PYTHONDONTWRITEBYTECODE=1
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests/test_phase451_budget_boundary.py -q -p no:cacheprovider
python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock          # mocked smoke; exit 0 = all checks pass
python -X utf8 benchmarks/tools/plan_stage_budgets.py               # estimated vs worst-case per stage
python -X utf8 tools/validate_knowledge_base.py && python -X utf8 tools/check_docs_consistency.py
python -X utf8 tools/build_studio_package.py --check && python -X utf8 tools/validate_studio_package.py
python -X utf8 tools/build_prompt_variants.py --check
python -X utf8 benchmarks/tools/verify_historical_exports.py
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
sha256sum benchmarks/data/synthetic_emails.json benchmarks/data/development_challenge.json benchmarks/data/phase31_synthetic.json
```
