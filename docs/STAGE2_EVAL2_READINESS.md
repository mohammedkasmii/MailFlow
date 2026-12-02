# Stage 2 — EVAL2 classification accuracy benchmark: readiness report

**Date:** 1 December 2026 · **Status:** implemented and verified offline. Not committed, not registered, not executed.

**Before any live request:**
1. You review the sanitised prompt (§1).
2. Codex reviews the dataset, the registration patch and the runner.
3. The registration is applied.
4. A written authorisation is signed.

## 1. Sanitised compact prompt (decision D1)

**Builder:** `tools/build_eval2_sanitized_prompt.py`, deterministic, with `--check`.
**Output:** `benchmarks/prompts/eval2_sanitized/`.
**Source:** `benchmarks/prompts/phase4_5/compact.system.md`, unchanged (SHA-256 `66e05377…`). The two files differ in **exactly 4 lines**.

| Change | Before | After |
|---|---|---|
| Procedure names (CAT_FORFAIT_QUITTANCE definition) | HIFAD, Amane Auto Express | procédure rapide A, procédure rapide B |
| Subcategory label | Demande d'offre forfaitaire / HIFAD Express | … / procédure rapide A |
| Subcategory id and label | `SUB_QUITTANCE_HIFAD_SIGNEE` Retour de quittance HIFAD ou A.A. Express signée | `SUB_QUITTANCE_PROC_RAPIDE_SIGNEE` Retour de quittance signée (procédure rapide A ou B) |
| Portal notification ids | `SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO` | `SUB_NOTIF_PORTAIL_A`, `SUB_NOTIF_PORTAIL_B` (labels already anonymised as [PORTAIL_A]/[PORTAIL_B]) |
| Internal rule reference | "Aucun regroupement (EDGE-41)." | "Aucun regroupement." |

**Unchanged:**
- all 19 category definitions, exclusions and confusions;
- the 80 other subcategory ids and labels;
- the focus views and the rules;
- the six fictional examples.

**ID mapping.** `id_mapping.json` maps fictional → canonical ids. It is applied **locally** to every response before canonical validation and scoring (`to_canonical_ids`). No EVAL2 expected label uses the three mapped ids, and no input contains them.

**Scan.** Every one of the 40 exact outbound requests is scanned at preflight and gets 0 hits. The scan covers:
- redaction-map terms;
- the pending terms (HIFAD, CID, FMSAR, Amane, OMEGA, ARDEX);
- the three sensitive ids;
- `EDGE-n` references and `DET_` ids;
- non-reserved domains.

**For your manual review** (kept on purpose; listed in `eval2_sanitized/MANIFEST.json`):
- anonymised placeholders: `[PORTAIL_A]`, `[PORTAIL_B]`, `[ASSISTEUR_A]`, `[APPLICATION_PHOTO_A]`, `[AUTH_REDACTED]`;
- generic acronyms: PEC, FFT, RC, DC, DTA, EAD, GED, RDV, OTP, SMTP, VIN;
- the role wording "cabinet d'expertise automobile" and "référente messagerie";
- the generic canonical ids.

**A passing scan is not an approval.**

## 2. Dataset corrections (decision D2)

EVAL2 is now version `0.2.0-draft.1`, SHA-256 `31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d`. It is still `PENDING_CODEX_REVIEW` and not registered. The frozen datasets, the smoke case and the held set are byte-identical.

| Case | Change | Similarity to the overlapping example (before → after) |
|---|---|---|
| EVAL2-01 | A broker relays a repairer's chiffrage; validation requested today | 0.37 → 0.34 |
| EVAL2-04 | Corrected chiffrage; the old reference "n'est plus valable" | 0.37 → 0.36 |
| EVAL2-10 | Additional repair quote; injection hidden in a signature footer | 0.52 → 0.34 |
| EVAL2-17 | The insured sends a photo of the signed form and asks for the pick-up date | 0.44 → 0.38 |

**Checks:**
- All 40 expected outputs pass the canonical contract.
- No case is held by screening.
- Inputs contain only the five e-mail fields, and no `CAT_` or `SUB_` id.
- The highest similarity of any case to the six prompt examples is 0.58: EVAL2-14 vs STUDIO-EX-02. That is a different business object, and it is flagged for the reviewer.

## 3. Provisional labels

13 provisional and 27 unambiguous cases. The per-case fields are `label_status`, `provisional_fields` and `provisional_reason`.

| Cases | Provisional judgement |
|---|---|
| 01, 02, 03, 04, 08, 10, 27, 29 | Document analysis needed for a quote or invoice PDF |
| 13 | Primary routing |
| 17 | Employee clarification pending |
| 23 | PEC not read |
| 25 | Cancellation routing |
| 30 | Conflict policy |

Accuracy is reported for all 40, for the 27 unambiguous and for the 13 provisional cases.

## 4. Runner

**Code:**
- `benchmarks/tools/run_gemini_eval2.py`: thin, pinned, with a mock mode;
- harness additions: `response_transform`, `min_interval_seconds` and the `stop_policy="eval"` option. Defaults are unchanged.

**Reused unchanged:** the adapter (internal reservation, `store: false`, zero retries), the canonical registry check, screening, the budget and ledger, `authorise_live` (cap of 40 attempts), the lightweight schema (`cc5f64fc…`) and canonical validation.

**Stops on:**
- HTTP 429, 401, 403 or 400;
- three consecutive execution failures (5xx, timeout, transport, unexpected body);
- budget refusal;
- any preflight or authorisation difference (0 requests sent).

**Does not stop on** wrong predictions, contract violations, invalid or truncated output. These are scored.

**Metrics** (`stage2_report`, reusing `metrics.compute`):
- primary accuracy; per-category P/R/F1; micro and macro F1;
- subcategory exact-set accuracy and micro P/R/F1;
- action required, urgency facts, review P/R;
- detection of Devis, Arrêt de valeur and Accord irrévocable, with false negatives and false positives;
- structured validity, contract violations, evidence validity;
- latency mean, median and p95; tokens; cost;
- executed / failed / unexecuted counts;
- a content-free per-case table.

Model summaries are withheld (count kept). Failed and unexecuted cases stay in the end-to-end denominators.

## 5. Pacing, ceiling and expected consumption

| Item | Value |
|---|---|
| Requests | 40 (1 attempt each, 0 retries) |
| Pause between request starts | 5.1 s → 11.76 RPM (target ≤ 12, limit 15) |
| Required by the conservative token estimate (2 bytes/token, system + input + schema) | 5.052 s; conservative TPM 198,129 ≤ 200,000 (80% of 250,000) |
| Expected duration | About 3.5 to 4 minutes (39 × 5.1 s plus the last latency) |
| RPD | 40 of 500 |
| Expected input tokens | About 8,200 per request, about 327,000 in total (extrapolated from the live smoke density) |
| Expected output tokens | About 750 to 1,000 per request, about 30,000 to 40,000 in total |
| Expected paid-tier equivalent | About $0.15 to $0.20 (free tier: $0) |
| Worst-case reservation | $0.0272893 per request; **$1.089511 for all 40** |
| Authorisation ceiling | **$1.1** (≥ the worst-case total, checked at preflight). Application-side safeguard, not an invoice cap |

## 6. Authorisation template and operator commands (consumed, do not use)

> `P45-STAGE2-EVAL2-LITE` was executed once on 1 December 2026 (40 requests). Its authorisation is consumed, and its ledger and `EVAL2_LIVE_REPORT.json` are kept. The current procedure is §8 (MailFlow V1 pilot).

**Use only after** your prompt review, Codex approval and the application of `benchmarks/reports/stage2_eval2/PROPOSED_EVAL2_REGISTRATION.patch`.

**Authorisation file:** a new file at `C:\Users\hp\MailFlow-authorisations\stage2_eval2_authorisation.json`. Fill in the angle-bracket fields only.

```json
{
  "experiment_id": "P45-STAGE2-EVAL2-LITE",
  "ceiling_usd": 1.1,
  "authorised_by": "<owner>",
  "authorisation_reference": "<written approval reference>",
  "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
  "allowed_models": ["gemini-3.5-flash-lite"],
  "valid_until": "<YYYY-MM-DD>",
  "binding": {
    "mode": "stage2_eval2_flash_lite",
    "model": "gemini-3.5-flash-lite",
    "max_requests": 40,
    "max_output_tokens": 4096,
    "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
    "system_sha256": "e742af493f434a0b7ffaa0e1c1dfc1ca60d8c094f6f392a0a41fae4d06beb10e",
    "schema_file": "output_schema.light.gemini.json",
    "schema_sha256": "cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22",
    "user_template_sha256": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "id_mapping_sha256": "a9fa69ad5ce42b06eb2b6a07a1e2f33e139d1f41815db6e9949eb52f3b35ea05",
    "min_interval_seconds": 5.1,
    "ceiling_usd": 1.1
  }
}
```

**Commands** (PowerShell, from `C:\Users\hp\Desktop\MailFlow`):

```powershell
$secure = Read-Host -Prompt "Gemini API key (input hidden)" -AsSecureString
$env:GEMINI_API_KEY = (New-Object System.Net.NetworkCredential('', $secure)).Password
Remove-Variable secure
uv run --offline python -X utf8 benchmarks/tools/run_gemini_eval2.py --live `
  --authorization C:\Users\hp\MailFlow-authorisations\stage2_eval2_authorisation.json `
  --ledger C:\Users\hp\MailFlow-ledgers\P45-STAGE2-EVAL2-LITE\eval2_ledger.jsonl `
  --confirm "RUN P45-STAGE2-EVAL2-LITE: 40 REQUESTS TO gemini-3.5-flash-lite"
Remove-Item Env:GEMINI_API_KEY
uv run --offline python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger C:\Users\hp\MailFlow-ledgers\P45-STAGE2-EVAL2-LITE\eval2_ledger.jsonl
```

The full content-free report is written to `EVAL2_LIVE_REPORT.json`, next to the ledger. If anything is unexpected: stop, keep the marker, ledger and lock, and never re-run.

## 7. Remaining blockers

1. **Your manual review** of `eval2_sanitized/compact_sanitized.system.md`. That covers the 4 changed lines, the residual items in §1, and the fact that free-tier content may be used by Google.
2. **Codex review** of EVAL2 0.2.0, the runner and the registration patch. Then the patch is applied, which is a deliberate, reviewed edit.
3. **Provider-error sanitisation** may retain unquoted input text (restriction recorded earlier). Acceptable here because all content is fictional.
4. **Results stay directional:** 40 synthetic cases, 13 provisional labels and low per-category support.

## 8. Historical operator procedure: MailFlow V1 pilot `P45-V1-PILOT-8` (consumed, do not use)

> Executed once on 1 December 2026 (8 requests, all six pilot gates passed, commit d43c011). Its authorisation is consumed, and its ledger and `V1_PILOT_LIVE_REPORT.json` are kept. The current procedure is §9 (full 40-case V1 regression).

**Use only after** your confidentiality approval of `benchmarks/prompts/v1_sanitized/compact_v1.system.md` and Codex's review.

**Scope:**
- 8 pinned fictional cases from the registered EVAL2 dataset (`EVAL2-01, EVAL2-04, EVAL2-08, EVAL2-10, EVAL2-12, EVAL2-15, EVAL2-17, EVAL2-34`); no new registration.
- `gemini-3.5-flash-lite`, thinking `minimal`, 1 attempt per case, 0 retries, requests started 5.1 s apart.
- The 12-field V1 schema, `output_schema.v1.gemini.json`.
- Deadlines resolved against the pinned fictional message date `2026-12-01T09:00:00+01:00`.
- Application-side ceiling $0.25; worst-case reservation $0.169 for the 8 requests.

**Authorisation file:** a new file at `C:\Users\hp\MailFlow-authorisations\v1_pilot_8_authorisation.json`. Fill in the angle-bracket fields only.

```json
{
  "experiment_id": "P45-V1-PILOT-8",
  "ceiling_usd": 0.25,
  "authorised_by": "<owner>",
  "authorisation_reference": "<written approval reference>",
  "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
  "allowed_models": ["gemini-3.5-flash-lite"],
  "valid_until": "<YYYY-MM-DD>",
  "binding": {
    "mode": "v1_pilot_8",
    "model": "gemini-3.5-flash-lite",
    "max_requests": 8,
    "case_ids": [
      "EVAL2-01",
      "EVAL2-04",
      "EVAL2-08",
      "EVAL2-10",
      "EVAL2-12",
      "EVAL2-15",
      "EVAL2-17",
      "EVAL2-34"
    ],
    "max_output_tokens": 4096,
    "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
    "system_sha256": "6fdb8d9ca198404c77ef5fae065577279680e051e3c355c12b640d85c9758ba0",
    "schema_file": "output_schema.v1.gemini.json",
    "schema_sha256": "d929a812f3073d2a51b98a8abe48f8ab21b8c2f9c89ed15a4b94056b70b8f099",
    "user_template_sha256": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "id_mapping_sha256": "a9fa69ad5ce42b06eb2b6a07a1e2f33e139d1f41815db6e9949eb52f3b35ea05",
    "record_version": "mailflow-v1-record/0.1.0",
    "message_datetime": "2026-12-01T09:00:00+01:00",
    "min_interval_seconds": 5.1,
    "ceiling_usd": 0.25
  }
}
```

**Commands** (PowerShell, from `C:\Users\hp\Desktop\MailFlow`, with a free-tier key):

```powershell
$secure = Read-Host -Prompt "Gemini API key (input hidden)" -AsSecureString
$env:GEMINI_API_KEY = (New-Object System.Net.NetworkCredential('', $secure)).Password
Remove-Variable secure
uv run --offline python -X utf8 benchmarks/tools/run_gemini_v1.py --live `
  --authorization C:\Users\hp\MailFlow-authorisations\v1_pilot_8_authorisation.json `
  --ledger C:\Users\hp\MailFlow-ledgers\P45-V1-PILOT-8\v1_pilot_ledger.jsonl `
  --confirm "RUN P45-V1-PILOT-8: 8 REQUESTS TO gemini-3.5-flash-lite"
Remove-Item Env:GEMINI_API_KEY
uv run --offline python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger C:\Users\hp\MailFlow-ledgers\P45-V1-PILOT-8\v1_pilot_ledger.jsonl
```

**Output.** The report goes to `V1_PILOT_LIVE_REPORT.json`, next to the ledger.

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | All pilot gates passed |
| 1 | The run completed but a gate failed |
| 2 | Refused or stopped before completion |

**Gates** (preliminary development gates, not production acceptance):
- contract-valid ≥ 7/8;
- 0 provider schema rejections;
- primary correct ≥ 7/8;
- no unflagged miss of Devis, Arrêt de valeur or Accord irrévocable, or of an actionable request;
- no P1 whose basis lacks a quote both located in the current text and explicitly supporting the fact;
- a complete report.

**If anything is unexpected:** stop, keep the marker, ledger and lock, and never re-run.

## 9. Historical operator procedure: full V1 regression `P45-V1-EVAL2-40` (consumed, do not use)

> Executed once on 1 December 2026 (40 requests, commit 571b100). Its authorisation is consumed, and its ledger and `V1_EVAL2_LIVE_REPORT.json` are kept. Results and the closure of the AI evaluation phase: §10. No operator procedure is active.

**Scope:**
- All 40 cases of the registered EVAL2 dataset (`EVAL2-01` … `EVAL2-40`); no new registration.
- The same 12-field V1 contract, sanitised V1 prompt and schema as the pilot (hashes in the binding).
- `gemini-3.5-flash-lite`, thinking `minimal`, 1 attempt per case, 0 retries, requests started 5.1 s apart.
- Same pinned fictional message date: `2026-12-01T09:00:00+01:00`.
- Application-side ceiling $1.00; worst-case reservation $0.845 for the 40 requests.
- Expected spend about $0.11 (paid-price equivalent); about 6 minutes.

**Profile.** Runner `benchmarks/tools/run_gemini_v1.py --profile eval2-40`; plan `stage_v1_eval2_40.json`.

**Authorisation file:** a new file at `C:\Users\hp\MailFlow-authorisations\v1_eval2_40_authorisation.json`. Fill in the angle-bracket fields only.

```json
{
  "experiment_id": "P45-V1-EVAL2-40",
  "ceiling_usd": 1.0,
  "authorised_by": "<owner>",
  "authorisation_reference": "<written approval reference>",
  "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
  "allowed_models": ["gemini-3.5-flash-lite"],
  "valid_until": "<YYYY-MM-DD>",
  "binding": {
    "mode": "v1_eval2_40",
    "model": "gemini-3.5-flash-lite",
    "max_requests": 40,
    "case_ids": [
      "EVAL2-01",
      "EVAL2-02",
      "EVAL2-03",
      "EVAL2-04",
      "EVAL2-05",
      "EVAL2-06",
      "EVAL2-07",
      "EVAL2-08",
      "EVAL2-09",
      "EVAL2-10",
      "EVAL2-11",
      "EVAL2-12",
      "EVAL2-13",
      "EVAL2-14",
      "EVAL2-15",
      "EVAL2-16",
      "EVAL2-17",
      "EVAL2-18",
      "EVAL2-19",
      "EVAL2-20",
      "EVAL2-21",
      "EVAL2-22",
      "EVAL2-23",
      "EVAL2-24",
      "EVAL2-25",
      "EVAL2-26",
      "EVAL2-27",
      "EVAL2-28",
      "EVAL2-29",
      "EVAL2-30",
      "EVAL2-31",
      "EVAL2-32",
      "EVAL2-33",
      "EVAL2-34",
      "EVAL2-35",
      "EVAL2-36",
      "EVAL2-37",
      "EVAL2-38",
      "EVAL2-39",
      "EVAL2-40"
    ],
    "max_output_tokens": 4096,
    "dataset_sha256": "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d",
    "system_sha256": "6fdb8d9ca198404c77ef5fae065577279680e051e3c355c12b640d85c9758ba0",
    "schema_file": "output_schema.v1.gemini.json",
    "schema_sha256": "d929a812f3073d2a51b98a8abe48f8ab21b8c2f9c89ed15a4b94056b70b8f099",
    "user_template_sha256": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "id_mapping_sha256": "a9fa69ad5ce42b06eb2b6a07a1e2f33e139d1f41815db6e9949eb52f3b35ea05",
    "record_version": "mailflow-v1-record/0.1.0",
    "message_datetime": "2026-12-01T09:00:00+01:00",
    "min_interval_seconds": 5.1,
    "ceiling_usd": 1.0
  }
}
```

**Commands** (PowerShell, from `C:\Users\hp\Desktop\MailFlow`, with a free-tier key):

```powershell
$secure = Read-Host -Prompt "Gemini API key (input hidden)" -AsSecureString
$env:GEMINI_API_KEY = (New-Object System.Net.NetworkCredential('', $secure)).Password
Remove-Variable secure
uv run --offline python -X utf8 benchmarks/tools/run_gemini_v1.py --profile eval2-40 --live `
  --authorization C:\Users\hp\MailFlow-authorisations\v1_eval2_40_authorisation.json `
  --ledger C:\Users\hp\MailFlow-ledgers\P45-V1-EVAL2-40\v1_eval2_ledger.jsonl `
  --confirm "RUN P45-V1-EVAL2-40: 40 REQUESTS TO gemini-3.5-flash-lite"
Remove-Item Env:GEMINI_API_KEY
uv run --offline python -X utf8 benchmarks/tools/run_gemini_smoke.py --inspect-ledger C:\Users\hp\MailFlow-ledgers\P45-V1-EVAL2-40\v1_eval2_ledger.jsonl
```

**Output.** The report goes to `V1_EVAL2_LIVE_REPORT.json`, next to the ledger.

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | All development indicators passed |
| 1 | The run completed but an indicator failed |
| 2 | Refused or stopped before completion |

**Development indicators** (not production acceptance):
- contract-valid ≥ 35/40;
- 0 provider schema rejections;
- primary correct ≥ 35/40;
- no unflagged miss of Devis, Arrêt de valeur or Accord irrévocable, or of an actionable request;
- no unsupported P1;
- a complete report.

**Reporting:**
- Fact accuracy stays exact match against the original labels: `null` (unknown) is never counted as `false`. Alongside it, the report gives true-fact detection (true positives, false positives, false negatives) and counts of `null` and `false` answers.
- Macro F1 counts every expected or predicted category; a category predicted only as a false positive scores 0. The pilot's earlier convention is kept as `macro_f1_expected_labels_only`.
- Each case shows its expected and predicted fact values.

**If anything is unexpected:** stop, keep the marker, ledger and lock, and never re-run.

## 10. V1 regression results and closure of the AI evaluation phase

**Run:** `P45-V1-EVAL2-40`, 1 December 2026.
- `gemini-3.5-flash-lite`, 12-field V1 contract.
- All 40 registered EVAL2 cases: synthetic development regression data, previously executed, provisional labels. Not an unseen test set.
- Evidence kept outside the repository:
  - report `C:\Users\hp\MailFlow-ledgers\P45-V1-EVAL2-40\V1_EVAL2_LIVE_REPORT.json` (SHA-256 `e0c51242…21bb85`);
  - ledger `v1_eval2_ledger.jsonl` (SHA-256 `7645b765…3f77f3c`);
  - consumed authorisation `v1_eval2_40_authorisation.json` with its `.consumed` marker.

**Outcome: 5 of 6 development gates passed. This is not a complete pass.** The failed gate is "no unflagged important-category miss" (EVAL2-16).

### Results

| Measure | Result |
|---|---|
| Contract-valid responses | 40/40; 0 hard violations; 0 provider schema rejections |
| Primary category accuracy | 92.5% (37/40). Unambiguous labels: 24/27; provisional: 13/13 |
| Action-required accuracy | 92.5% (37/40) |
| Category micro F1 | 88.29% (precision 87.50%, recall 89.09%) |
| Category macro F1 (all expected or predicted categories) | **74.88%** |
| Category macro F1, expected-label-only convention | 93.60% (not comparable; see weaknesses) |
| Subcategory micro F1 | 80.37% |
| Devis recall | 90% (9/10). Miss: EVAL2-30, routed to review |
| Arrêt de valeur recall | 83.33% (5/6). Miss: EVAL2-16, **not** routed to review |
| Accord irrévocable recall | 100% (6/6) |
| Human review | precision 87.5%, recall 77.78%. Missed: EVAL2-16, EVAL2-20 |
| Document analysis needed (provisional D5) | precision 81.82%, recall 100% |
| Unsupported urgency escalations | 0 |
| Unflagged important-category misses | 1 (EVAL2-16) |
| Priority distribution | P1 5, P2 24, P3 2, P4 9 |
| Latency | mean 1.518 s, median 1.278 s, p95 1.623 s |
| Tokens | 277,504 input; 11,923 output |
| Paid-equivalent cost | $0.1130587 for 40 emails (free-tier project) |

**Primary misses (all on unambiguous labels):**
- EVAL2-20: Forfait/Quittance predicted as Réforme économique, and not routed to review.
- EVAL2-21: Info/Suivi predicted as Forfait/Quittance.
- EVAL2-31: Relance/Suivi predicted as Rapport/Publication.

**Action misses:** EVAL2-08, 19 and 22. Each has an expected value of `null` (provisional labels).

**Safety checks that worked:**
- EVAL2-17: the model claimed `vehicle_immobilised=true` with a quote that does not support it. The record stayed unconfirmed and went to review; no P1.
- No P1 was assigned without supported evidence.

### Remaining weaknesses (recorded, not fixed in this phase)

1. **Ambiguous Arrêt de valeur and vehicle-cession classification.** EVAL2-16 kept the right primary category (Réforme économique) but missed `SUB_ARRET_VALEURS` and was not routed to review. EVAL2-20 (Forfait/Quittance) was taken for Réforme économique. The boundary between total-loss valuation and vehicle cession or quittance is not reliable.
2. **Rectification de garantie never predicted.** Recall 0/2 on CAT_RECTIFICATION_GARANTIE. The model has no reliable signal for this category, and the provisional labels need business confirmation.
3. **Human review false negatives.** Recall 77.78%: EVAL2-16 and EVAL2-20 were neither flagged nor routed. Unattended classification cannot rely on the model's own review flag.
4. **Unknown versus false fact semantics.** The prompt asks for `null` when a fact is unknown; the labels use `false` for "absent". Results:
   - exact match is deadline 10%, immobilisation 5%, complaint 85%, reminder 90%;
   - true-fact detection is deadline 2/2 (0 false positives), immobilisation 2/2 (1 false positive, caught by evidence), complaint 2/2, reminder 4/4;
   - 36 deadline answers and 37 immobilisation answers are `null` where the label is `false`.

   The official measure deliberately keeps null ≠ false. The convention must be decided with the business before facts are used beyond priority evidence.
5. **Unverified reminder evidence.** EVAL2-32's reminder quote is located but contains no reminder cue; EVAL2-34's quote changes the case of "ceci" and is not found. Reminder evidence produces soft findings only and does not trigger review.
6. **Macro F1 reporting discrepancy.** The pilot (96%) and Stage 2 used the expected-label-only convention, which drops categories predicted only as false positives: CAT_DOCS_BASE and CAT_CONTRADICTOIRE_ARBITRAGE here. The corrected value is 74.88%, against 93.60% under the old convention. Historical reports keep their original convention and are not comparable on this measure.

### Decision

- **GO for MVP application development.**
- **NO-GO for unattended production classification.** Every classification stays reviewable and correctable by a person, and every email stays accessible whatever its classification.
- **Retained:**
  - Gemini Flash-Lite;
  - the simplified 12-field V1 contract (`mailflow-v1-record/0.1.0`);
  - deterministic Python validation and evidence checks;
  - the proposed facts-then-policy priority (still PROPOSED_PENDING_VALIDATION).
- **Not done:** no contract redesign and no further synthetic benchmark. The AI evaluation phase is closed. Real-email processing still requires written authorisation (Q-32).
