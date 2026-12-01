# Gemini model and pricing research — 1 December 2026

**Purpose:** current, sourced inputs for the Phase 4.5 direct-Gemini benchmark. Nothing was called or purchased. Earlier reports' model IDs and prices were **not** reused; everything below was re-read on **2026-12-01**.

**Source pages.** The `ai.google.dev/gemini-api/docs/*` pages now redirect to `aistudio.google.com/docs/*`, and the Vertex AI pages to `docs.cloud.google.com`. Most pages show no "last updated" date; the per-model pages show a "Latest update" month. Prices change: two increases are already announced. **Re-verify every figure before a live run or a budget decision.**

## 1. Candidate models (Gemini Developer API, paid Standard tier)

| Model ID | Family | Lifecycle (2026-12-01) | Shutdown | Thinking levels (default) | Input / output price per 1M tokens | Cached input / storage | Context / max output |
|---|---|---|---|---|---|---|---|
| `gemini-3.5-flash-lite` | Flash-Lite | Stable, released 21 Jul 2026 | None announced | minimal, low, medium, high (minimal) | **$0.30 / $2.50** | $0.03 / $1.00 per 1M tokens per hour | 1,048,576 / 65,536 |
| `gemini-3.1-flash-lite` | Flash-Lite | Stable, released 7 May 2026 | **7 May 2027** (replacement: 3.5 Flash-Lite) | minimal, low, medium, high (minimal) | $0.25 / $1.50 (audio input $0.50) | $0.025 / $1.00 | 1,048,576 / 65,536 |
| `gemini-3.8-flash` | Flash | Stable, released 2 Sep 2026 | None announced | low, medium, high (medium) | **$0.75 / $3.75 until 31 Dec 2026; $1.50 / $7.50 from 1 Jan 2027** | $0.075 → $0.15 / $0.50 → $1.00 | 1,048,576 / 65,536 |
| `gemini-3.6-flash` | Flash | Stable, released 21 Jul 2026 | None announced | minimal, low, medium, high (medium) | Same as 3.8 Flash | Same as 3.8 Flash | Not fetched |

**Lifecycle notes.**
- `gemini-2.5-flash` and `gemini-2.5-pro` **shut down on 1 December 2026** and auto-route to 3.5 Flash-Lite and 3.8 Flash respectively.
- `gemini-3.7-flash` and `gemini-3.5-flash` are no longer selectable; they route to 3.8 and 3.6 Flash.
- There is no stable Pro model; `gemini-3.1-pro-preview` is a preview.
- The Gemini 4 models (`gemini-4-carbon`, `-argon`, `-neon`, `-hydrogen`) show no lifecycle badge on the pages read, so their stability is **unverified**.

**Benchmark choice.**
- **Flash-Lite candidate: `gemini-3.5-flash-lite`.** `gemini-3.1-flash-lite` is cheaper but shuts down in five months.
- **Flash candidate: `gemini-3.8-flash`.** It has the newest stable release and no shutdown date; 3.6 Flash has identical prices.

Other price tiers on the pricing page: Batch and Flex are about half of Standard; Priority is about 1.8× Standard. Thinking tokens are billed as output. Search grounding is not needed. The free tier uses data "to improve our products", so it must not be used for MailFlow content.

## 2. Capabilities relevant to MailFlow

| Capability | Documented (2026-12-01) | Uncertainty |
|---|---|---|
| Structured output | `response_format` with `mime_type: application/json` and a JSON `schema`. Supported keywords: type, properties, required, additionalProperties, enum, format, minimum/maximum, items, prefixItems, minItems/maxItems, anyOf, `$ref`. **Ignored**: minLength/maxLength, uniqueItems and similar. Very large schemas may be rejected with 400 | The 4.5k-token MailFlow schema (83-value enum) is untested against the size limit. Constrained decoding guarantees shape, **not** correctness; MailFlow re-validates everything |
| Thinking | `generation_config.thinking_level`. Flash-Lite 3.5: minimal/low/medium/high (default minimal, "near-off"). Flash 3.8: low/medium/high (default medium; no off) | Thinking-token volume per e-mail is unmeasured. It is billed as output and counts toward `max_output_tokens` |
| Temperature | Gemini 3.6+ ignores temperature/top_p/top_k and returns deprecation headers; a future release will reject them with 400 | Not sent by the adapter |
| Context caching | Implicit caching on by default (Gemini 2.5+), best-effort, up to 24 h, no storage fee. Minimum 4,096 input tokens for Gemini 3. Explicit caches only via **GenerateContent** (not Interactions) | 3.5 Flash-Lite is not listed in the implicit-caching table; its minimum and discount are assumed from the "Gemini 3" rule |
| Document understanding | PDF and Office files up to 1,000 PDF pages / 50 MB. Gemini 3 bills about 560 tokens per page at the default medium resolution | Out of scope until Phase 4.6 authorization |
| APIs | **Interactions API** (`POST /v1beta/interactions`, `x-goog-api-key`); `store` defaults to true, and paid-tier stored interactions are kept **55 days**, so the adapter sends `store: false`. GenerateContent remains "fully supported" (legacy); its REST structured-output field names are inconsistent across pages | Retry/back-off guidance and the error-code list were not found; the adapter retries only 429/5xx/timeouts, bounded |
| Usage metadata | Interactions `usage`: `total_input_tokens`, `total_output_tokens`, `total_thought_tokens`, `total_cached_tokens`, `total_tokens`; `countTokens` endpoint exists | Whether the response schema is counted in input tokens is unverified (the simulation assumes yes) |
| Rate limits | Per project: RPM, TPM, RPD (RPD resets at midnight PT). Tier 1 needs a linked billing account; Tier 1 spend cap $10 per rolling 10 minutes. **Model-specific Tier-1 RPM/TPM for 3.5 Flash-Lite and 3.8 Flash are not listed** (shown in AI Studio) | To read in AI Studio after billing is set up |
| API keys | New AI Studio keys are restricted "auth keys" (from 28 May 2026); unrestricted standard keys are rejected | Key handling: environment only, never in the repository |

## 3. Gemini Developer API vs Vertex AI

| Topic | Gemini Developer API (paid) | Vertex AI |
|---|---|---|
| Data use | Paid services: prompts and responses are **not used to improve products**. Logged "for a limited period" (duration not stated) only for abuse detection; data "may be stored transiently or cached in any country". No human review mentioned for paid. No zero-data-retention option described | No training on customer data without permission. Zero data retention is achievable: keep request-response logging off, set `store=false` (Interactions), turn off caching, and avoid Search/Maps grounding (3 and 30 days of logging) |
| Region | Morocco is an available country | Regional and multi-regional endpoints (`us`, `eu`), but "endpoints don't guarantee data residency or in-region ML processing". Per-model regional availability (e.g. europe-west1) **not confirmed** (page cells did not render) |
| Prices | As in §1 | **Not retrieved** (page rendered client-side) — open item |
| Setup | API key per restricted project; billing tiers | Google Cloud project, IAM, service accounts; more governance controls |

**Assessment.** Both satisfy "no training on paid data".
- **Vertex AI** documents stronger governance: zero retention and controllable logging. That makes it the better production candidate if confidentiality requirements dominate (PSR-06, NF-13).
- **The Developer API** is simpler for an offline-to-first-live benchmark.

The benchmark adapter targets the Developer API Interactions endpoint. A Vertex variant would need its own endpoint and authentication and was **not** built. **The final provider is undecided.**

## 4. Exchange rate

USD→MAD **9.855**: Bank Al-Maghrib's rate for 2 October 2026, as reported by Hespress; the latest found on 2026-12-01. No November or December 2026 rate was found. The dirham floats within a ±5% band around a 60% EUR / 40% USD basket. **Replace with the current official rate** from bkam.ma ("Cours de change indicatifs") before any decision.

## 5. Open items

1. Vertex AI prices and per-region model availability, including europe-west1.
2. Tier-1 rate limits for the two models (visible in AI Studio only).
3. The implicit-cache minimum and discount for 3.5 Flash-Lite.
4. Whether the response schema counts as input tokens, and the size limit for the MailFlow schema.
5. Retention duration of abuse logs on the paid Developer API.
6. The current MAD rate.
7. Whether `Api-Revision: 2026-05-20` (seen in examples) is required. The adapter omits it.

## Sources (accessed 2026-12-01)

- [Models](https://aistudio.google.com/docs/models); per-model pages [gemini-3.8-flash](https://aistudio.google.com/docs/models/gemini-3.8-flash), [gemini-3.5-flash-lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite), [gemini-3.1-flash-lite](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite)
- [Pricing](https://aistudio.google.com/docs/pricing) · [Deprecations](https://aistudio.google.com/docs/deprecations)
- [Interactions API](https://aistudio.google.com/docs/interactions) · [Interactions API reference](https://aistudio.google.com/api-reference/interactions-api) · [Text generation](https://aistudio.google.com/docs/text-generation)
- [Structured output](https://aistudio.google.com/docs/structured-output) · [Thinking](https://aistudio.google.com/docs/thinking) · [Caching](https://aistudio.google.com/docs/caching)
- [Rate limits](https://aistudio.google.com/docs/rate-limits) · [Document processing](https://aistudio.google.com/docs/document-processing) · [Tokens](https://aistudio.google.com/docs/tokens) · [API keys](https://aistudio.google.com/docs/api-key)
- [Gemini API additional terms](https://aistudio.google.com/docs/terms) (effective 23 Mar 2026) · [Available regions](https://aistudio.google.com/docs/available-regions)
- [Vertex AI data governance](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance) · [Vertex AI locations](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/locations) · [Vertex AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing) (not rendered)
- [Hespress — dirham/dollar, October 2026](https://fr.hespress.com/458603-change-en-decembre-le-dirham-sest-apprecie-face-au-dollar-et-deprecie-vis-a-vis-de-leuro.html) · [Bank Al-Maghrib](https://www.bkam.ma/)
