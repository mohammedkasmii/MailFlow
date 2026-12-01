# Phase 4.5.2 — Stage 1 readiness corrections: completion report

**Date:** 1 December 2026 · **Status:** offline corrections complete; submitted for independent Codex review; **not self-approved**.

> **Update (1 December 2026, free-tier one-request corrections):**
> - The registration proposed in §3 has been **applied** on the owner's instruction, adjusted only in its provenance wording.
> - The two-request mode is now **fail-closed** until the owner records the pending confidentiality decision.
> - A separate one-request synthetic mode exists.
>
> See [FREE_TIER_ONE_REQUEST_COMPLETION_REPORT.md](FREE_TIER_ONE_REQUEST_COMPLETION_REPORT.md). The statements below describe the state at the time of this report.

**What was not done.**
- No live inference, paid call, API key, billing or Gmail/Studio/production access, and no GPU use.
- No Git operation and no Stage 2 work.
- EVAL2 is unchanged and unregistered. **No dataset is registered**: the registry change is only *proposed* (§3).

Neither agent authorises live expenditure.

**Safety snapshot (before any edit):** `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.5.2-20261201T0148Z.tar.gz` (sidecar `OK`).
**Codex review read:** the Phase 4.5.1 independent review, local Codex session of 1 December 2026, 01:44 UTC.

## 1. The three confirmed defects

| Codex finding | Root cause | Correction | Regression tests |
|---|---|---|---|
| **High — reservation bypass.** A caller-supplied no-op hook pointing at the granted budget let a live-mode client send a request with no reservation | The client trusted a caller object's `budget` attribute and called its methods | **Reservation is internal and mandatory** (`adapter.py`). `call()` has no hook parameter. The live client reads its budget **only from the sealed `LiveGrant`**, checked on every call; `client.budget` is read-only; a budget passed with a grant is refused. Before **every** attempt, the client computes the bound from the exact system, user and schema text it will send. It transmits only after `reserve` has written the record durably (fsync). A refused or failed reservation (`BudgetError`, `OSError`) transmits nothing. The grant also caps HTTP attempts. Uncertain outcomes still retain the full reservation | `test_codex_noop_hook_bypass_is_closed` (exact reproduction: `TypeError`, 0 requests, ledger `open` only; read-only budget); `test_failed_durable_reservation_transmits_nothing`; `test_live_attempt_cap_is_enforced_by_the_client`; all Phase 4.5.1 reservation tests ported to the internal path |
| **High — registry bypass.** An injected, unpinned in-memory registry gave an unregistered dataset a live grant | `authorise_live` trusted the registry the dataset was verified with, and only rejected the literal source string `test_fixture` | `authorise_live` and `recheck_live` **re-read the file and re-verify it against the canonical registry file** (`synthetic_boundary.REGISTRY_PATH`, loaded through `SyntheticRegistry.load`, which refuses any scope missing from the in-code `REVIEWED_SCOPES`). They require the same digest, kind (`facts`), entry point (`gemini_harness`) and case digest. `run_benchmark` calls `recheck_live` **immediately before** live execution. Injected registries and arbitrary datasets stay offline-only. The dataset's self-declared `review_status` is no longer a gate (it was never proof); the reviewed registry scope is the single authority. This keeps the reviewed smoke file byte-identical (`81fa74c3…`) | `test_codex_registry_bypass_is_closed` (exact reproduction with a temporary dataset: refused, 0 requests); `test_registration_is_rechecked_immediately_before_live_execution` (registration withdrawn after the grant: refused, no reservation); `test_unregistered_datasets_are_refused_by_the_canonical_registry`; `test_live_path_requires_verified_granted_dataset_and_reserves_every_attempt` |
| **Medium — smoke continued after a failed first request** | `run_smoke` stopped only on HTTP 400 or a budget halt | `run_smoke` stops after the **first failed compatibility check of any kind** and records the failed checks. There is no retry, no fallback model and no schema change. Unexpected response structures are now classified (`unexpected`) instead of raising | `test_smoke_stops_after_any_failed_first_check`, parametrised over 14 responses: HTTP 400, 429 and 500, timeout, transport error, invalid JSON, local contract failure, missing usage, partial usage, invalid usage type, malformed `steps`, non-object body, `failed`, `incomplete`. Each sends **exactly 1 request**. Budget refusal sends 0 requests. A second-request failure is reported |

## 2. Exact proposed live smoke configuration (pinned in `run_gemini_smoke.py`)

| Item | Pinned value |
|---|---|
| Entry point | `python -X utf8 benchmarks/tools/run_gemini_smoke.py --live …` (prepared; **never executed**) |
| Dataset | `benchmarks/data/phase4_5_1/smoke_case.json`, SHA-256 `81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4`, kind `facts`, entry point `gemini_harness`. It must be in the canonical registry **and** `REVIEWED_SCOPES` |
| Requests | `S1-LITE` = `gemini-3.5-flash-lite`, thinking `minimal`, **then** `S1-FLASH` = `gemini-3.8-flash`, thinking `low` |
| Prompt and schema (identical for both) | `compact.system.md` `66e05377…02ec4`, `output_schema.gemini.json` `84957267…15139`, `user_template.txt` `b1cf0b72…0f664` |
| Per request | `max_output_tokens` 4,096; `max_retries` 0; 1 repeat; timeout 60 s; no escalation or fallback |
| Request body | Exactly `model`, `store: false`, `system_instruction`, `input`, `response_format`, `generation_config`. No tools, grounding, previous interaction or caching (static check) |
| HTTP attempts | **At most 2 in total**, enforced by the client through the grant |
| Ceiling | Application-side, shared, **exactly $0.25** |
| Worst-case reservation | $0.0337894 + $0.1484670 = **$0.1822564**. Recalculated from the current files and unchanged; it matches Codex. It leaves $0.0677436 |
| Authorisation | `LiveAuthorization` JSON for experiment `P45-STAGE1-SMOKE`: ceiling 0.25, the pinned digest, exactly the two models, a named authoriser, a reference and a validity date |
| Operator confirmation | Exact phrase `RUN P45-STAGE1-SMOKE MAX 0.25 USD`, plus `GEMINI_API_KEY` in the environment |
| Ledger | New file only, absolute path, **outside** temporary directories. An existing ledger, lock or consumed authorisation refuses |
| Stop rule | Any failed check on request 1 means request 2 is never sent |

Any difference refuses **before** a marker, ledger or HTTP client is created (tested on 10 variations). The only side effects of a started run are, in order:
1. the authorisation-consumed marker;
2. the new ledger;
3. at most 2 requests;
4. the report.

## 3. Proposed registry change (prepared, NOT applied)

**File:** `benchmarks/reports/phase4_5_2/PROPOSED_STAGE1_REGISTRATION.patch`. It is a unified diff with CRLF preserved; apply it with `patch --binary -p1`.

| File | Change |
|---|---|
| `benchmarks/synthetic_dataset_registry.json` | +1 entry: the smoke digest, `facts`, `gemini_harness`, with basis and review fields. **No other dataset** |
| `benchmarks/src/mailflow_benchmark/synthetic_boundary.py` | +1 `REVIEWED_SCOPES` tuple |
| `benchmarks/tests/test_phase422_corrections.py` | +1 `PINNED_REGISTRY_SCOPES` tuple. The three places must agree (Phase 4.2.2 rule) |
| `benchmarks/tests/test_phase422_closure.py` | The narrowing count goes 4 → 5. The historical-entry provenance pins skip the smoke entry, which has its own review fields |
| `benchmarks/tests/test_phase451_budget_boundary.py` | The "smoke not registered" guards become "only the smoke case is registered for `gemini_harness`". EVAL2 and the held set stay unregistered |

**Verification without applying it to the real tree.**
- `patch --dry-run --binary -p1` applies cleanly.
- In an isolated copy with the patch applied:
  - the full suite gives **382 passed** in both encodings;
  - the live preflight passes every pinned check and stops only at the missing `GEMINI_API_KEY`;
  - nothing is created (no ledger, no marker).
- In the real tree, the same command is refused with `UnregisteredDatasetError`.

**When applying:** set `registered_on` to the approval date if it differs from 2026-12-01.

## 4. Before / after reproduction evidence (mocked HTTP, fictional data)

`benchmarks/tools/reproduce_phase451_bypasses.py` runs the same probes on any tree.

| Probe | Before (pre-4.5.2 snapshot) | After (current tree) |
|---|---|---|
| A. No-op hook on a live-mode client | `REQUEST_SENT_WITHOUT_RESERVATION`; 1 request; ledger `["open"]` | `REFUSED: TypeError`; **0 requests**; ledger `["open"]` |
| B. Injected in-memory registry | `GRANT_OBTAINED_AND_REQUEST_SENT`; 1 request | `REFUSED: ExecutionBoundaryError`; **0 requests** |
| C1. Smoke after invalid JSON | 2 requests (Lite, then Flash); `stopped: null` | **1 request**; stopped: `correlation, json_parsed, local_contract_valid` |
| C2. Smoke after missing usage | 2 requests; `stopped: null` | **1 request**; stopped: 4 usage/cost checks |

As in Codex's reproduction, the "before" probe B used a temporary non-pending copy, because the 4.5.1 code refused the self-declared pending status. In the "after" tree, probe A first needs a grant, which is possible only after a canonical registration. The probe simulates the proposed registration in-process for that purpose.

## 5. Validation

| Check | Result |
|---|---|
| Offline suite, Windows default encoding | **382 passed** (342 previous + 40 new or parametrised) |
| Offline suite, UTF-8 mode | **382 passed** |
| Suite with the proposed registration applied (isolated copy) | **382 passed** in both encodings |
| Mocked smoke (`--mock`) | 2 requests, 10/10 checks each. The regenerated `SMOKE_MOCK_REPORT.json` differs only in its note wording ("not a guaranteed provider invoice cap") |
| `STAGED_BUDGET.{md,json}` | Byte-identical on regeneration |
| KB validator; docs consistency | PASS; PASS |
| Studio package; prompt variants | `--check` REPRODUCIBLE, 58/58 PASS; REPRODUCIBLE |
| Historical artifacts | `HISTORICAL_ARTIFACT_SHA256.txt`: all match |
| Historical prompt exports | 7/7, with only the pre-existing Phase 3 label drift |
| Frozen datasets | `248715…`, `e799aa…`, `1b4e4d…` unchanged |
| EVAL2 and held set | `7d9a4244…`, `beb0b3c7…` unchanged |
| Registry file | `7ea36848…`, unchanged from the snapshot |
| `.git` | Unchanged (3 files) |

## 6. Ledger operating procedure (supervised Stage 1 only)

This is an **application-side spending safeguard, not a guaranteed provider invoice cap**. Google bills what it bills; the ledger records what MailFlow allowed itself to send.

**Before the run**
1. Use a fresh directory per experiment, durable and **outside** temporary or automatically cleaned folders, for example `C:\Users\hp\MailFlow-ledgers\P45-STAGE1-SMOKE\`. The tool refuses temp locations.
2. The ledger, its `.lock` and `<authorisation>.consumed` must **not** exist. The tool refuses otherwise.

**During the run**
- One process only (exclusive lock).
- Every reservation is written and flushed before the request is sent.

**After the run**
- Read-only check: `run_gemini_smoke.py --inspect-ledger <ledger>`. It verifies the hash chain and shows the totals and any unsettled reservations, without writing.
- Keep the ledger, the report and the marker.
- Compare with the provider's billing when it becomes available.

**If anything is unexpected** (an interrupted run, a missing, damaged or inconsistent ledger, a leftover lock, or a refusal you do not understand):
1. **Stop.**
2. Do not delete the marker, lock or ledger.
3. Do not re-run. The tool never resumes or recreates a ledger, and a consumed authorisation cannot be reused.
4. Reconcile manually with `--inspect-ledger`, treating every unsettled reservation as spent.
5. Any further execution needs a **new experiment id, a new authorisation and a new ledger**.

## 7. Operator commands for a future authorised execution (do NOT run now)

Prerequisites, in order:
1. Codex approves these corrections and the registry patch.
2. The owner applies the patch and the suite passes.
3. The owner signs a written authorisation.
4. Billing and a restricted key are arranged (Q-33).
5. Prices and models are re-verified on the day.

PowerShell, repository root:

```powershell
# 0. Integrity before anything
$env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONPATH = "benchmarks/src"
python -m pytest benchmarks/tests -q -p no:cacheprovider
uv run python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock          # must exit 0

# 1. Durable folders outside the repository and outside Temp
New-Item -ItemType Directory -Force C:\Users\hp\MailFlow-ledgers\P45-STAGE1-SMOKE
New-Item -ItemType Directory -Force C:\Users\hp\MailFlow-authorisations

# 2. Authorisation file (owner fills authorised_by / reference / valid_until). Keep it outside the repo.
@'
{"experiment_id": "P45-STAGE1-SMOKE", "ceiling_usd": 0.25,
 "authorised_by": "<owner name>", "authorisation_reference": "<written approval reference>",
 "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
 "allowed_models": ["gemini-3.5-flash-lite", "gemini-3.8-flash"], "valid_until": "<YYYY-MM-DD>"}
'@ | Set-Content -Encoding utf8 C:\Users\hp\MailFlow-authorisations\stage1_smoke_authorisation.json

# 3. Restricted key for THIS shell only (never in a file, never in the repository)
$k = Read-Host "Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($k))

# 4. The run: at most two HTTP requests
uv run python -X utf8 benchmarks/tools/run_gemini_smoke.py --live `
  --authorization C:\Users\hp\MailFlow-authorisations\stage1_smoke_authorisation.json `
  --ledger C:\Users\hp\MailFlow-ledgers\P45-STAGE1-SMOKE\smoke_ledger.jsonl `
  --confirm "RUN P45-STAGE1-SMOKE MAX 0.25 USD"

# 5. Remove the key and inspect (read-only)
Remove-Item Env:GEMINI_API_KEY
uv run python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger C:\Users\hp\MailFlow-ledgers\P45-STAGE1-SMOKE\smoke_ledger.jsonl
```

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | All checks passed |
| 1 | Ran, but a check failed (stopped, recorded) |
| 2 | Refused before or while starting |

The report goes to `SMOKE_LIVE_REPORT.json` next to the ledger. It is content-free: statuses, token counts, amounts and check results.

## 8. Deferred Stage 2 dataset tasks (recorded, not done)

EVAL2 is not modified or registered in this phase. These tasks are also recorded in [PHASE_4_5_STAGED_PLAN.md](PHASE_4_5_STAGED_PLAN.md) §4.

1. Rewrite **EVAL2-01, -04, -10 and -17** to reduce semantic overlap with STUDIO-EX-01, -09, -14 and -04.
2. Obtain the employee's answer on whether the documents in **EVAL2-17** must be verified before proceeding.
3. Keep the seven reviewed judgement calls as **provisional benchmark labels**.

## 9. Remaining limitations

1. **In-process trust.** The boundary stops misuse through the public API: hooks, injected registries, arbitrary datasets and substituted budgets. Code running in the same Python process can still patch module globals or bypass frozen dataclasses. The tests use exactly that to simulate the proposed registration.
2. **Ledger.** Deleting the whole ledger, or truncating its tail, is not detectable by the application. The consumed-authorisation marker blocks re-runs, but it can also be deleted by hand. The procedure in §6 is the control.
3. **Unverified until a live run:**
   - Google's acceptance of this schema;
   - the real usage fields;
   - whether thinking counts toward `max_output_tokens`;
   - real token counts against the byte bound.

   A failed bound halts the budget.
4. **Billing.** The first request may be billed even when the run stops after it. The application cannot cap Google's invoice; Google-side controls remain an owner decision (Q-33).
5. **Confirmation phrase.** It is a deliberate-typing check, not authentication. The authorisation file is the operator's record.
6. **`__pycache__` folders.** Some exist under `benchmarks/` from earlier test and review runs. They were left untouched.

## 10. Codex reproduction instructions (offline)

```bash
export PYTHONDONTWRITEBYTECODE=1
# 1. Suite, both encodings
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
# 2. Before/after probes (mocked HTTP)
mkdir -p /tmp/old452 && tar -xzf /c/Users/hp/MailFlow-safety-snapshots/MailFlow-pre-phase-4.5.2-20261201T0148Z.tar.gz -C /tmp/old452
python -X utf8 benchmarks/tools/reproduce_phase451_bypasses.py --root /tmp/old452/MailFlow   # bypasses succeed
python -X utf8 benchmarks/tools/reproduce_phase451_bypasses.py                               # all refused
# 3. Smoke: mocked success; constrained live entry refused today
python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock
PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests/test_phase451_budget_boundary.py -q -p no:cacheprovider -k "smoke or codex or live"
# 4. Proposed registration, in a COPY only
cp -r . /tmp/mf_copy && cd /tmp/mf_copy && patch --binary -p1 < benchmarks/reports/phase4_5_2/PROPOSED_STAGE1_REGISTRATION.patch \
  && PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
# 5. Integrity
python -X utf8 tools/validate_knowledge_base.py && python -X utf8 tools/check_docs_consistency.py
python -X utf8 tools/build_studio_package.py --check && python -X utf8 tools/build_prompt_variants.py --check
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
```
