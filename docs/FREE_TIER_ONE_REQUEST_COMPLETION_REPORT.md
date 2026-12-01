# Free-tier one-request smoke test — targeted corrections: completion report

**Date:** 1 December 2026 · **Base:** commit `22960bde2463e251a01391394af14620af5113a2` (Codex-reviewed).
**Status:** offline work complete; **not committed**; submitted for independent Codex review; not self-approved.

**What was not done.**
- No live inference, API key use, credential handling or billing activation.
- No access to Gmail, agency data or production, no Ollama, no Studio upload, and no Git commit or push.
- Frozen datasets, historical artifacts, the canonical taxonomy and the Phase 4.5 prompt variants are unchanged.

**Safety snapshot (before any edit):** `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-freetier-onerequest-20261201T1528Z.tar.gz` (sidecar `OK`).

> **Active experiment (current):** `P45-FREE-TIER-ONE-REQUEST-LIGHT`, with the lightweight provider schema. Use the authorisation template and commands in **§9** only. The experiment `P45-FREE-TIER-ONE-REQUEST` (§7) is **consumed**: it ran once and received HTTP 400. Its authorisation, marker and ledger are kept as historical records.

**Recommendation: GO for exactly one fictional free-tier request, conditional on Codex approving these changes.** Owner decisions are needed only for the two-request mode (§3.4).

## 1. Files changed and why

| File | Change | Why |
|---|---|---|
| `benchmarks/synthetic_dataset_registry.json` | +1 entry: smoke digest, kind `facts`, entry point `gemini_harness` | Blocker 1 (canonical registry) |
| `benchmarks/src/mailflow_benchmark/synthetic_boundary.py` | +1 `REVIEWED_SCOPES` tuple | Blocker 1 (the code pin must agree) |
| `benchmarks/tests/test_phase422_corrections.py` | +1 `PINNED_REGISTRY_SCOPES` tuple | Blocker 1 (the test pin must agree) |
| `benchmarks/tests/test_phase422_closure.py` | Narrowing count 4 → 5. Historical provenance pins skip the smoke entry | Blocker 1 (stale assumption) |
| `benchmarks/tests/test_phase451_budget_boundary.py` | "Smoke not registered" guards become "only the smoke case is registered for `gemini_harness`". Two-request live tests set the confidentiality flag explicitly | Blockers 1 and 3 |
| `tools/build_compat_synthetic.py` (new) | Deterministic builder of the synthetic payload, with `--check` and a forbidden-term scan | Blocker 3 |
| `benchmarks/prompts/compat_synthetic/*` (new, generated) | Synthetic instructions, neutral-id schema, local contract schema, sub→parent map, template, manifest | Blocker 3 |
| `benchmarks/prompts/phase4_5/experiments/stage1_one_request_free_tier.json` (new) | Pinned one-request plan | Blocker 2 |
| `benchmarks/src/mailflow_benchmark/gemini/config.py` | Variant `synthetic_compat` added | Blocker 2 |
| `benchmarks/src/mailflow_benchmark/gemini/harness.py` | Optional explicit `contract=` (synthetic schema and map) and `load_contract()`. The canonical contract stays the default | Blocker 2 (local validation of the neutral response) |
| `benchmarks/tools/run_gemini_smoke.py` | One-request mode (`--mock-one-request`, `--live-one-request`). Two-request mode fail-closed on the pending confidentiality decision. Content-free error printing | Blockers 2 and 3 |
| `benchmarks/tests/test_free_tier_one_request.py` (new) | 46 tests | Verification |
| `benchmarks/reports/free_tier_one_request/{MOCK_REPORT,OUTBOUND_REQUEST_MOCK}.json` (new) | Mock evidence, including the exact request received by the mock | Verification |
| `benchmarks/prompts/phase4_5/experiments/stage1_smoke.json` | Note text only (registration, fail-closed); configurations unchanged | Stale documentation |
| `docs/PHASE_4_5_2_COMPLETION_REPORT.md`, `docs/PHASE_4_5_STAGED_PLAN.md` | Update banners (registration applied, new mode) | Stale documentation |
| `docs/FREE_TIER_ONE_REQUEST_COMPLETION_REPORT.md` (new) | This report | — |

## 2. Before and after, per blocker

| Blocker | Before | After |
|---|---|---|
| **1. Registration** | Canonical registry: 3 historical datasets. Any live run on the smoke case was refused with `UnregisteredDatasetError` | **Checks done:** full SHA-256 re-checked: `81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4`. Input and provenance reviewed: fictional `exemple.invalid` sender, bracketed placeholders, generic French, one PDF filename; the expected labels are never sent. The Phase 4.5.2 patch was inspected, then applied (`patch --binary`); only its provenance wording was changed. **Result:** exactly one new scope, `(81fa74c3…, facts, gemini_harness)`, in the registry, `REVIEWED_SCOPES` and the test pin. EVAL2, the held set and every other scope are unchanged. Duplicate-digest rejection and canonical re-verification immediately before execution are untouched and still tested |
| **2. One-request mode** | Only `--live` existed: 2 requests, Lite then Flash, compact payload | New, separately named `--live-one-request` and `--mock-one-request`. The old `--live` mode keeps its pins and tests and is now **fail-closed** (§3.4). The full pinned list is in §2.1 |
| **3. Outbound payload** | The compact payload sends HIFAD (×4), "Amane Auto Express" (×1), and `SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO`, `SUB_QUITTANCE_HIFAD_SIGNEE` in both the instructions and the schema | The one-request mode sends a **synthetic-only payload**: no knowledge-base content, no canonical identifier, no pending term. The **exact serialized request** is scanned before transmission (§3) |

### 2.1 One-request mode: pinned conditions (any difference refuses before anything is created or sent)

| Item | Pinned value |
|---|---|
| Experiment and mode | `P45-FREE-TIER-ONE-REQUEST` / `free_tier_one_request_compat` (plan file `stage1_one_request_free_tier.json`) |
| Dataset | The registered `smoke_case.json`, digest `81fa74c3…`, kind `facts`, entry point `gemini_harness`. Re-verified against the canonical registry at preflight and again immediately before execution |
| Request | **Exactly one HTTP attempt** (grant `max_attempts=1`, enforced by the client) to `gemini-3.5-flash-lite`, thinking `minimal`, `max_output_tokens` 4,096, timeout 60 s, 0 retries. No escalation, fallback or second model |
| Body | Exactly `model`, `store: false`, `system_instruction`, `input`, `response_format`, `generation_config`. No tools, grounding, previous interaction, background, stream or caching |
| Payload | `benchmarks/prompts/compat_synthetic/`. All 5 sent or validation files are pinned by SHA-256 (§5) |
| Screening | The same harness path as before: pre-inference screen, outbound scan, second screen (a held case makes **0** requests); local schema and contract validation against the neutral contract; content-free records |
| Reservation | Worst case at **paid** prices before transmission: **$0.0263305** (input bound 53,635 tokens × $0.30/M + 4,096 × $2.50/M). Ceiling **$0.05**. The free tier does not disable it |
| Authorisation | Its own JSON file. `LiveAuthorization` fields plus a `binding` object that must equal: mode, model, `max_requests` 1, `max_output_tokens` 4,096, dataset digest, system, schema, template and contract-schema hashes, and the ceiling. An authorisation for the two-request mode is refused, and the reverse too (tested) |
| Confirmation | `RUN P45-FREE-TIER-ONE-REQUEST: ONE REQUEST TO gemini-3.5-flash-lite` (different from the two-request phrase) |
| Ledger and marker | A new durable ledger outside temporary folders, plus its own `<authorisation>.consumed` marker, written before the ledger. An existing ledger or lock refuses. A missing, damaged or deleted ledger never resets the authorisation, because the marker remains (tested) |
| Failure | Stop after the single request, whatever failed. Errors print our own content-free messages; any other exception prints its class name only |

## 3. Outbound payload confidentiality findings

### 3.1 Current compact payload (two-request mode)

The exact serialized request was built for the smoke case: system 22,390 bytes, input 510, schema 10,901, metadata 199.

| Finding | Where | Owner decision status (Phase 4.3.1 report §6) |
|---|---|---|
| "HIFAD" ×4, including "HIFAD Express" | Instructions | **Pending** (decision 3) |
| "Amane Auto Express" ×1 | Instructions | **Pending** (decision 3) |
| `SUB_QUITTANCE_HIFAD_SIGNEE` | Instructions and schema | **Pending** (decisions 1 and 3) |
| `SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO` (portal names embedded in canonical ids; the prose shows `[PORTAIL_A]` and `[PORTAIL_B]`) | Instructions and schema | **Pending** (decision 1) |
| Redaction-map terms (organisations, systems, organisation codes) | — | 0 hits |
| Domains | Input | Only `exemple.invalid` (reserved, fictional) |
| CID, FMSAR | — | 0 hits (an earlier naive count of `CID` was a false positive inside "décides" and "INCIDENT") |
| Industry acronyms in prose (ADR, DTA, EAD, FFT, GED, PEC, RDV, OTP, SMTP, VIN, JSON, PDF) | Instructions and schema | Generic sector or technical acronyms; **not classified by the owner**, and absent from the synthetic payload |
| Product and process words (MailFlow, Studio, "ADR-006", "Phase 4.3") | Schema title and description | Internal project references; absent from the synthetic payload |

I do **not** declare any of these non-confidential.

### 3.2 Synthetic payload actually sent by the one-request mode

The request was captured from the mock transport in `OUTBOUND_REQUEST_MOCK.json` and inspected by the tests.

| Part | Content | Scan |
|---|---|---|
| `system_instruction` (3,359 bytes) | Generic French rules: security, synthetic ids, facts and evidence, attachments, consistency. **No** taxonomy names, definitions, examples or knowledge-base prose | 0 hits |
| `input` (510 bytes) | The fictional smoke e-mail after screening (`message_ref`, `security_screen_status`, sender `atelier.eval@exemple.invalid`, placeholders, one PDF name) | 0 hits; only the reserved domain |
| `response_format.schema` (8,957 bytes serialized) | Same structure as the Phase 4.5 schema; `CAT_S01–S19`, `SUB_S01–S83`, `DOC_S01–S19`; version `synthetic-compat/0.1.0`; neutral title and description | 0 hits |
| Metadata | `model`, `store: false`, `generation_config {minimal, 4096}`; headers `x-goog-api-key`, `content-type` and the httpx defaults | 0 hits |

**What the scan checks** (`tools/build_compat_synthetic.py`):
- every redaction-map term (all groups; only labels are printed);
- the pending terms HIFAD, CID, FMSAR, Amane, OMEGA and ARDEX, including inside identifiers;
- all 121 canonical category, subcategory and document-type ids, `DET_*` and the canonical schema version;
- MailFlow, Studio, ADR- and "Phase 4";
- non-reserved domains.

The builder and the one-request preflight both run it, on the exact serialized body. **Positive control:** the same scanner flags HIFAD, Amane, OMEGA and ARDEX in the canonical payload (tested).

**Residual vocabulary still sent** (listed in full in `compat_synthetic/MANIFEST.json`):
- 40 property names (for example `urgency_facts`, `vehicle_immobilised`);
- 51 contract enum values (for example `REQUEST_VALIDATION`, `MISSING_ATTACHMENT`, `BROKER_REFERENCE`, `ESCALADE_DIRECTION`);
- 9 generic French field descriptions, plus the neutral schema description.

These are MailFlow-authored generic contract words. None is an organisation, system, procedure code or domain, and none is on the owner's pending list. Together with the fictional e-mail, they reveal only the general business domain (vehicle-repair quotes and claims).

### 3.3 What the one-request test will NOT validate

Also recorded in the manifest:
- acceptance of the **real** canonical ids (the neutral ids have the same counts and a similar shape);
- acceptance and token cost of the ~22 KB compact instructions;
- classification quality or any business behaviour;
- the canonical schema title, description and version value;
- the priority policy.

### 3.4 Owner decisions

| Decision | Needed for | Status |
|---|---|---|
| Classify HIFAD, CID, FMSAR and "Amane Auto Express", and decide whether named systems and portals may appear, including inside canonical ids (Phase 4.3.1 decisions 1 and 3) | The **two-request** compact mode, and any later live use of the real prompt or schema | **Pending.** The two-request mode is fail-closed (`COMPACT_PAYLOAD_OWNER_APPROVED = False`). Recording the decision is a reviewed code change |
| (Optional) Whether revealing the general business domain through generic contract vocabulary to the free tier is acceptable | One-request mode | **Not required** by the stated rules (no names). Raised because Google's free tier **uses content to improve its products** |

## 4. Tests and results

| Command (repository root, offline) | Result |
|---|---|
| `env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider` | **428 passed** |
| `PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider` | **428 passed** |
| `python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock-one-request --write` | Exit 0: 1 request, 10/10 checks, 0 findings. Reports byte-identical on re-run |
| `python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock` (old two-request mock) | Exit 0 |
| `python -X utf8 tools/build_compat_synthetic.py --check` | REPRODUCIBLE |
| KB validator; docs consistency | PASS; PASS |
| Studio package `--check` and validator; prompt variants `--check` | REPRODUCIBLE, PASS; REPRODUCIBLE |
| `HISTORICAL_ARTIFACT_SHA256.txt`; historical exports | All match; 7/7 (only the pre-existing Phase 3 label drift) |
| Frozen datasets, EVAL2 and the held set | `248715…`, `e799aa…`, `1b4e4d…`, `7d9a42…`, `beb0b3…`: unchanged |

**New tests** (`test_free_tier_one_request.py`, 46 including parametrised cases):

- **Payload:**
  - reproducibility and hash pins;
  - scan clean, with the positive control on the canonical payload;
  - identical structure to the Phase 4.5 schema (keys, nesting, `anyOf`, patterns, bounds, enum sizes);
  - canonical taxonomy and variants unchanged.
- **The request actually passed to the mocked HTTP layer:**
  - method and URL;
  - exact body keys, model, `store: false`, `generation_config`;
  - absence of tools, previous id, background, stream and temperature;
  - system text and schema equal to the pinned files;
  - the input carries the screened case;
  - header names;
  - 0 findings.
- **Failures** (mock: HTTP 400, 429 and 500, timeout, malformed JSON, contract failure, schema failure, missing usage, unexpected structure; live path with HTTP patched: 6 of them): **exactly 1 request**, stopped, content-free.
- **Zero requests:**
  - security-held input;
  - budget refusal;
  - 15 preflight refusals: the two-request phrase, each binding field, a missing binding, the two-request experiment id, extra models, a different ceiling, a relative ledger, no key;
  - a tampered dataset or prompt;
  - a forbidden term injected into the exact body;
  - a withdrawn canonical scope;
  - the two-request mode (fail-closed).
- **Authorisation and ledger:**
  - cross-mode authorisations are rejected both ways;
  - a missing or damaged ledger never resets the authorisation;
  - the success path sends exactly 1 request, leaves a hash-chained ledger and consumes the authorisation;
  - a re-run is refused.
- **Paid safeguards and the old mode:** the reservation uses paid prices ($0.0263305). All Phase 4.5.1 and 4.5.2 budget, boundary and two-request tests still pass, with the flag set explicitly where they exercise the two-request live path.

## 5. SHA-256 values

| Item | SHA-256 |
|---|---|
| `benchmarks/data/phase4_5_1/smoke_case.json` | `81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4` |
| `compat_synthetic/synthetic_compat.system.md` | `6d3fb6dbd4703f3d87c3c8382a29fa348d0889d2a1641db2d37908845091f8ba` |
| `compat_synthetic/output_schema.gemini.json` (sent) | `75bf3ddef37d86ab830b2a4b19f9d5749cce188f0f9b943b42f0cfa0772469ef` |
| `compat_synthetic/user_template.txt` (sent wrapper) | `b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664` |
| `compat_synthetic/contract_schema.json` (local only) | `fef1b38542bce20a665de80bd182f132952c86bcf89febff4a160ef7dbc06c31` |
| `compat_synthetic/sub_parent.json` (local only) | `92050ef0a74a265398037bca4b41e04e95259e6c452f87725d274ba50e4898ff` |
| `compat_synthetic/MANIFEST.json` | `b0519f6993c072a68aa1ed0f2d10eba53365f9883cff773a9a844187a01f6fed` |
| `experiments/stage1_one_request_free_tier.json` | `9bb0b119c8f99e078e49df71c94d58b06528b658901a985cb5c51665bac8bfe4` |
| `benchmarks/synthetic_dataset_registry.json` (after) | `e92acecbf00241826e4a077df17e92c500bdf5a839e1aeaff9889b4c0c4bf12b` (before: `7ea36848…`) |
| Unchanged: `compact.system.md`, Phase 4.5 `output_schema.gemini.json` | `66e05377…02ec4`, `84957267…15139` |

## 6. Official documentation checked (1 December 2026)

| Fact | Source |
|---|---|
| `POST https://generativelanguage.googleapis.com/v1beta/interactions`, header `x-goog-api-key`. Body fields `model`, `system_instruction`, `input`, `response_format`, `generation_config` (`thinking_level`, `max_output_tokens`), `store`, `tools`, `previous_interaction_id`. Statuses `completed`, `incomplete`, `failed`… Usage fields `total_input_tokens`, `total_output_tokens`, `total_thought_tokens`, `total_cached_tokens` | https://aistudio.google.com/api-reference/interactions-api/create-interaction |
| `store=false` gives stateless behaviour. Stored interactions are retained 1 day on the free tier and 55 days on the paid tier | https://aistudio.google.com/docs/interactions |
| `gemini-3.5-flash-lite` is listed as **Stable** and is in the Interactions supported-models table | https://aistudio.google.com/docs/models, https://aistudio.google.com/docs/models/gemini-3.5-flash-lite, https://aistudio.google.com/docs/interactions |
| Thinking levels for this model: minimal (default), low, medium, high. `max_output_tokens` "including thought tokens". Thinking billed as output | https://aistudio.google.com/docs/thinking |
| Structured output uses `response_format {type:"text", mime_type:"application/json", schema}`. Nullable is documented as a `type` array including `"null"`. `minLength`/`maxLength` are ignored by the server. **`anyOf` and `pattern` are not in the documented keyword list.** Over-complex schemas give `400 INVALID_ARGUMENT` | https://aistudio.google.com/docs/structured-output |
| Free tier: "Available on free tier: yes", input and output "Free of charge". **Free tier "Used to improve our products: Yes"**; paid "No". Paid prices $0.30 input / $2.50 output per 1M tokens | https://aistudio.google.com/docs/pricing |
| Free-tier rate limits for this model: not published on the page; shown in AI Studio | https://aistudio.google.com/docs/rate-limits |

Mocked tests do **not** establish live compatibility.

The schema shape (`anyOf` nullables, 9 `pattern` keywords) is exactly what this request should test; a `400` is a valid, recorded outcome. Two differences are noted but deliberately not changed, because the schema-simplification strategy says not to change the schema silently:
- the documentation examples also send an `Api-Revision` header, which the adapter does not;
- the documentation prefers `type` arrays to `anyOf`.

## 7. Historical operator command: consumed experiment `P45-FREE-TIER-ONE-REQUEST` (do not use)

> Kept for the record. This authorisation was consumed on 1 December 2026 (HTTP 400 "too many states for serving"). The current implementation refuses this template and this confirmation phrase (tested). For the active experiment, use **§9**.

All preflight conditions are satisfied offline, except two: a real key in the operator's shell, and a signed authorisation file. Run this **only after Codex approves these changes and the owner authorises the request.**

**Authorisation file**, kept outside the repository at `<AUTH_PATH>`. Fill in the angle-bracket fields:

```json
{"experiment_id": "P45-FREE-TIER-ONE-REQUEST", "ceiling_usd": 0.05,
 "authorised_by": "<owner>", "authorisation_reference": "<written approval reference>",
 "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
 "allowed_models": ["gemini-3.5-flash-lite"], "valid_until": "<YYYY-MM-DD>",
 "binding": {"mode": "free_tier_one_request_compat", "model": "gemini-3.5-flash-lite", "max_requests": 1,
             "max_output_tokens": 4096,
             "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
             "system_sha256": "6d3fb6dbd4703f3d87c3c8382a29fa348d0889d2a1641db2d37908845091f8ba",
             "schema_sha256": "75bf3ddef37d86ab830b2a4b19f9d5749cce188f0f9b943b42f0cfa0772469ef",
             "user_template_sha256": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
             "contract_schema_sha256": "fef1b38542bce20a665de80bd182f132952c86bcf89febff4a160ef7dbc06c31",
             "ceiling_usd": 0.05}}
```

**Command.** Run it in a shell where the operator has set `GEMINI_API_KEY` personally. Never put the key in a file, a command line or the repository. `<LEDGER_PATH>` is a new file in a durable folder outside Temp.

```powershell
uv run python -X utf8 benchmarks/tools/run_gemini_smoke.py --live-one-request `
  --authorization <AUTH_PATH> `
  --ledger <LEDGER_PATH> `
  --confirm "RUN P45-FREE-TIER-ONE-REQUEST: ONE REQUEST TO gemini-3.5-flash-lite"
# afterwards (read-only):
uv run python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger <LEDGER_PATH>
```

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | All 10 checks passed |
| 1 | The request ran but a check failed (stopped; no second request) |
| 2 | Refused before or while starting |

The content-free report is written to `ONE_REQUEST_LIVE_REPORT.json` next to the ledger. Ledger procedure: [PHASE_4_5_2_COMPLETION_REPORT.md](PHASE_4_5_2_COMPLETION_REPORT.md) §6. If anything is unexpected: stop, keep the marker, ledger and lock, and never re-run.

## 8. Remaining limitations and recommendation

1. **Compatibility scope.** The request tests the API, the schema **shape** and the local pipeline, not the real MailFlow prompt or identifiers (§3.3). The documented schema subset omits `anyOf` and `pattern`, so a 400 is plausible and would be a useful finding.
2. **Free tier.** Google may use free-tier content to improve its products. The payload is synthetic and name-free, but it reveals the general business domain.
3. **Application-side controls only.** The reservation ($0.0263305 at paid prices) and the ledger do not cap any provider invoice. On the free tier nothing should be billed, but this is not verified.
4. **In-process trust and ledger tail truncation.** Unchanged from Phase 4.5.2 §9.
5. **Unverified until live:** real usage fields, whether thinking stays within `max_output_tokens`, real input tokens against the byte bound, and the unpublished free-tier rate limits.
6. **Two-request mode.** Fail-closed pending the owner's confidentiality decisions (§3.4).

**Recommendation:** **GO** for exactly one fictional free-tier request in the one-request mode, **after** Codex reviews the actual changes. **NO-GO** for the two-request compact mode until the owner's confidentiality decisions are recorded.

## Addendum: lightweight schema integration (after the live HTTP 400)

**Date:** 1 December 2026 · **Status:** offline only; not committed; pending Codex review.

**What happened.** The consumed experiment `P45-FREE-TIER-ONE-REQUEST` received HTTP 400 `invalid_request`: "too many states for serving". A standalone diagnostic with the lightweight schema (`compat_synthetic/output_schema.light.gemini.json`, SHA-256 `cc5f64fc…d1ef22`) returned HTTP 200.

**New experiment.** `P45-FREE-TIER-ONE-REQUEST-LIGHT`:
- plan file: `stage1_one_request_free_tier_light.json`;
- confirmation phrase: `RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite`.

It uses the lightweight schema in every step:
1. the authorisation binding (`schema_file`, `schema_sha256`);
2. preflight pins;
3. outbound body construction and the confidentiality scan;
4. the input bound and the reservation ($0.021511 at paid prices; ceiling $0.05);
5. transmission;
6. mapping to the canonical contract (`schema_version` added), followed by full local validation.

**Unchanged.**
- Model `gemini-3.5-flash-lite`, the Interactions API, `thinking_level: minimal`, 4,096 output tokens, one attempt, zero retries, and every security and budget control.
- The original schema, the consumed authorisation, its ledger and its mock evidence.

**Production-data restriction (Codex note).** Provider-error sanitisation redacts keys, bearer and authorisation values, e-mail addresses and long *quoted* fragments. Unquoted input text echoed by the provider could still remain in the stored, 300-character-limited message. Until this is addressed, live runs that store provider errors are limited to **fictional content only**. That is the case for this experiment.

## 9. Historical operator procedure: `P45-FREE-TIER-ONE-REQUEST-LIGHT` (consumed, do not use)

> Executed once on 1 December 2026 (HTTP 200, all checks passed). Its authorisation is consumed and its ledger is kept. The current procedure is the V1 pilot in [STAGE2_EVAL2_READINESS.md](STAGE2_EVAL2_READINESS.md) §8.

**Pinned values (from the implementation):**

| Item | Value |
|---|---|
| Experiment ID | `P45-FREE-TIER-ONE-REQUEST-LIGHT` |
| Mode | `free_tier_one_request_compat_light` |
| Model | `gemini-3.5-flash-lite`, thinking `minimal`, `max_output_tokens` 4,096, timeout 60 s |
| Requests | Exactly 1 HTTP attempt, 0 retries, no fallback |
| Provider schema | `benchmarks/prompts/compat_synthetic/output_schema.light.gemini.json`, SHA-256 `cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22` |
| Input upper bound | 37,570 tokens |
| Reserved cost (paid-price worst case) | $0.021511 |
| Authorisation ceiling | $0.05 |
| Confirmation phrase | `RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite` |

**Authorisation file.** Create a **new** file at `C:\Users\hp\MailFlow-authorisations\free_tier_one_request_light_authorisation.json`, outside the repository; never reuse the consumed one. Fill in the angle-bracket fields only:

```json
{
  "experiment_id": "P45-FREE-TIER-ONE-REQUEST-LIGHT",
  "ceiling_usd": 0.05,
  "authorised_by": "<owner>",
  "authorisation_reference": "<written approval reference>",
  "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
  "allowed_models": ["gemini-3.5-flash-lite"],
  "valid_until": "<YYYY-MM-DD>",
  "binding": {
    "mode": "free_tier_one_request_compat_light",
    "model": "gemini-3.5-flash-lite",
    "max_requests": 1,
    "max_output_tokens": 4096,
    "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
    "system_sha256": "6d3fb6dbd4703f3d87c3c8382a29fa348d0889d2a1641db2d37908845091f8ba",
    "schema_file": "output_schema.light.gemini.json",
    "schema_sha256": "cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22",
    "user_template_sha256": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "contract_schema_sha256": "fef1b38542bce20a665de80bd182f132952c86bcf89febff4a160ef7dbc06c31",
    "ceiling_usd": 0.05
  }
}
```

**Commands** (PowerShell, from `C:\Users\hp\Desktop\MailFlow`). The ledger file must not exist yet; the tool creates it. The key is typed into a hidden prompt: it is never printed, stored in a file or recorded in history.

```powershell
$secure = Read-Host -Prompt "Gemini API key (input hidden)" -AsSecureString
$env:GEMINI_API_KEY = (New-Object System.Net.NetworkCredential('', $secure)).Password
Remove-Variable secure
uv run --offline python -X utf8 benchmarks/tools/run_gemini_smoke.py --live-one-request `
  --authorization C:\Users\hp\MailFlow-authorisations\free_tier_one_request_light_authorisation.json `
  --ledger C:\Users\hp\MailFlow-ledgers\P45-FREE-TIER-ONE-REQUEST-LIGHT\one_request_ledger.jsonl `
  --confirm "RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite"
Remove-Item Env:GEMINI_API_KEY
uv run --offline python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger C:\Users\hp\MailFlow-ledgers\P45-FREE-TIER-ONE-REQUEST-LIGHT\one_request_ledger.jsonl
```

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | All checks passed |
| 1 | The request ran but a check failed (stopped; no second request) |
| 2 | Refused before or while starting |

**Output.** The content-free report goes to `ONE_REQUEST_LIVE_REPORT.json`, next to the ledger. It contains the HTTP status, the sanitised provider error, the checks, the usage, the latency, and the estimated and reserved cost.

**If anything is unexpected:** stop, keep the marker, ledger and lock, and never re-run.
