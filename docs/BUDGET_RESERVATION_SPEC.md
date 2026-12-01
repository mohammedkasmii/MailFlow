# Experiment budget: reservation and reconciliation specification (Phase 4.5.1, corrected in 4.5.2)

**Date:** 1 December 2026 · **Status:** implemented offline. It has run only with mocked transports and is **pending Codex review**.

> **Phase 4.5.2 corrections** ([PHASE_4_5_2_COMPLETION_REPORT.md](PHASE_4_5_2_COMPLETION_REPORT.md)):
> - Reservation is internal to the live client. There are no caller hooks.
> - Live authorisation re-verifies the dataset against the canonical registry and `REVIEWED_SCOPES`, and again immediately before execution.
> - A dataset's self-declared status is no longer a gate. The registry is the single authority.
> - The grant caps the number of HTTP attempts.
> - Ledger modes `new` and `resume` exist, plus a read-only `inspect_ledger`.

**Code:** `benchmarks/src/mailflow_benchmark/gemini/budget.py`, `execution.py`, `adapter.py`, `harness.py`.
**Tests:** `benchmarks/tests/test_phase451_budget_boundary.py`.

> **Limit.** These are application-side controls. They bound what MailFlow allows itself to send, and they compute costs from the published price table and the usage that Google reports. They are **not a guarantee of the amount Google finally invoices**. Google-side controls, such as billing alerts and project quotas, remain separate decisions (Q-33).

## 1. Authorisation (before any client exists)

A live run needs a `LiveAuthorization` with all of the following:

| Field | Rule |
|---|---|
| `ceiling_usd` | Finite and > 0. At most 50 (tooling hard limit; more needs a code change and review). 0, a negative value, NaN, infinity, a boolean, a string or a missing value is refused. |
| `experiment_id`, `authorised_by`, `authorisation_reference` | Non-empty |
| `dataset_sha256` | 64 lowercase hex characters, equal to the `VerifiedDataset` digest |
| `allowed_models` | Non-empty; known models only. It must cover every configuration model and escalation model. |
| `valid_until` | ISO date, not expired |

`authorise_live(authorization, dataset, configs, budget, *, max_attempts)` returns a `LiveGrant` only if every rule below holds.

| Check | Refused when |
|---|---|
| Dataset type | It is not a `VerifiedDataset` |
| Dataset source | It comes from a test-fixture registry |
| Canonical registration (4.5.2) | Re-reading the file and re-verifying it against the canonical registry file and `REVIEWED_SCOPES` fails, or gives a different digest, kind, entry point or case digest. The registry object the dataset was first verified with, and its source string, are never trusted |
| Attempt cap (4.5.2) | `max_attempts` is missing or not a positive integer |
| Digest | The dataset digest differs from the authorised digest |
| Models | A configuration model is not allowed by the authorisation |
| Budget | The budget's experiment id or ceiling differs from the authorisation, or the budget is halted |

**Live client rules (Phase 4.5.2).**
- `GeminiInteractionsClient` without a mock transport requires a valid `LiveGrant`. `allow_live` was removed, so a boolean alone never authorises inference.
- A refused construction happens **before** the HTTP client is created (tested).
- The client takes its budget **only from the sealed grant**, checked on every call:
  - `budget` is a read-only property;
  - passing a budget with a grant is refused;
  - `call()` has no hook parameter.
- Before every attempt, the client computes the worst-case bound from the exact system text, user text and schema it is about to send. It transmits only after `ExperimentBudget.reserve` has durably written (fsync) the `reserve` record. A refused or failed reservation (`BudgetError` or `OSError`) transmits nothing.
- The client refuses:
  - a model outside the grant;
  - any attempt beyond the grant's `max_attempts`.
- `harness.run_benchmark` calls `recheck_live` immediately before execution: the canonical registry is re-verified and the digest must equal the grant's.

## 2. One shared budget

One `ExperimentBudget` per authorised experiment. It covers every configuration, model, repeat, retry and escalation.

- `run_experiment` passes the same object to every configuration.
- The client reserves internally **before each HTTP attempt**, including retries (Phase 4.5.2).
- Offline, a mock client may carry an `ExperimentBudget` for accounting tests; `run_benchmark(budget=…)` must then be that same object.
- Escalation calls reserve like any other call.

## 3. Worst-case reservation (before every potentially billable attempt)

```
input_upper_tokens = bytes_utf8(system) + bytes_utf8(user) + 3 × bytes_utf8(schema JSON) + 2048
reserve_usd        = (input_upper_tokens × max input price over all price periods of the model
                      + max_output_tokens × max output price over all price periods) / 1e6
```

| Element | Why it is conservative | Assumption verified by |
|---|---|---|
| UTF-8 bytes for text | A token covers at least one byte | Stage 1 check `input_tokens_within_reserved_bound` |
| 3 × schema bytes | The provider may render the schema more verbosely than its JSON | Same check |
| +2,048 margin | Request envelope, role markers | Same check |
| Highest price of any period | Covers the Flash price doubling on 1 January 2027, whatever the run date | — |
| `max_output_tokens` at the output price | Thinking is billed as output and is **assumed** to count toward `max_output_tokens` | Stage 1 check `output_and_thinking_within_max_output`. A violation in any run halts the budget |
| No cached-input discount | Caching can only lower the bill | — |

**Refused as unbounded:**
- an unknown model;
- a non-integer or non-positive input bound;
- an input bound above 200,000 tokens (long-context tiers are not modelled);
- a missing `max_output_tokens`, or one outside 1…65,536.

**The reservation is refused (no request is sent)** when `amount > ceiling − spent − outstanding reservations`. The check and the reservation run under one lock.

**Typical figures** (generated in `benchmarks/reports/phase4_5_1/STAGED_BUDGET.md`):

| Request | Worst-case reservation |
|---|---|
| Compact Flash-Lite | ≈ $0.034 |
| Compact Flash | ≈ $0.149 |

The heuristic estimates are about 8× lower for Flash-Lite and 7× lower for Flash.

## 4. Settlement after each attempt

| Outcome of the attempt | Charged to the budget | Ledger event |
|---|---|---|
| HTTP 200, interaction `completed` or `incomplete` (`completed_json`, `invalid_json`, `truncated`), and `total_input_tokens`, `total_output_tokens` and `total_thought_tokens` **reported** as integers | Actual cost from usage. Input minus cached at the input price, cached at the cached price, output + thinking at the output price. Prices are the **highest effective on the day before, of, or after** the settlement date (UTC; covers the billing time-zone boundary) | `reconcile_actual` |
| Usage missing or partial (any of the three counts absent) | **Whole reservation** | `retain_uncertain` |
| Timeout, transport error, HTTP 4xx/5xx, unparseable body, `failed` or unknown interaction status | **Whole reservation** | `retain_uncertain` |
| Process crash between reservation and settlement | **Whole reservation**, at the next start | `retain_uncertain` (`unreconciled_at_restart`) |

**Fields.**
- An absent `total_cached_tokens` counts as 0. This is conservative, since cached input is cheaper.
- An absent thought count is never assumed to be 0.

**Halt.** If a reconciled cost exceeds its reservation, or output + thinking exceeds `max_output_tokens`:
- the budget writes `halt`;
- every later reservation is refused;
- the harness stops the run.

## 5. Ledger (audit and persistence)

| Aspect | Rule |
|---|---|
| Format | Append-only JSON lines, written with `fsync`. Each record carries `prev_sha256` and its own `sha256` (hash chain). Events: `open`, `resume`, `reserve`, `refuse`, `reconcile_actual`, `retain_uncertain`, `halt` |
| Content-free | Only experiment id, timestamps, reservation ids (hash-derived), model ids, token counts, amounts, HTTP status, status code and reasons. A test checks the allowed keys and the absence of e-mail text and of the key |
| Restart / resume | The ledger is replayed at start. Spending and the halt state survive, and outstanding reservations are retained. A `resume` event records the state. Reservation ids are prefixed by a session number, so a re-run never reuses an id |
| Ceiling | A ledger's ceiling cannot change. A new ceiling needs a new experiment id. A ledger of another experiment is refused |
| Tampering | Editing, inserting or deleting a record **before the last one** breaks the chain, and the budget refuses to open |
| Concurrency | Threads: one mutex around check-and-reserve (tested with 20 threads). Processes: an exclusive `.lock` file next to the ledger, created with `O_EXCL`. A second process is refused. After a crash, a person inspects the ledger, then removes the lock |

**Documented limits.**
- Truncating the **last** records, or deleting the whole ledger, cannot be detected by the application.
  - A truncated `reserve` without its settlement is still retained as spent.
  - Ledger location, backups and Google-side billing alerts are the operator's controls.
- The Interactions API cannot cancel a request already sent. A timed-out request may still be billed, which is why its reservation is retained.

## 6. Retries

| Stage | Automatic retries |
|---|---|
| Stage 1 smoke | **Disabled** (`max_retries: 0`, enforced by `run_gemini_smoke.load_plan`) |
| Stage 2 (proposed) | 0. A failed request is reported as a failure, and a re-run needs a new authorisation |

When retries are configured, each attempt is reserved and settled separately (tested: 503, 503, 200 → 3 reservations, 2 retained, 1 reconciled).

## 7. Reporting

Each call record carries separate cost fields:
- `cost_usd_estimated`: usage × the dated price table at `price_date`, or `null` without reliable usage;
- `budget_reserved_usd`;
- `budget_charged_usd`;
- `budget_reconciled` (per attempt).

`metrics.compute` reports estimated cost, budget reserved, budget charged, and the number of calls without reliable usage. **None of them is presented as an invoice.**
