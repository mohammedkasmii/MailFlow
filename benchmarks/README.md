# MailFlow local LLM benchmark

Independent, sequential Ollama benchmark using **71 original synthetic French emails** (40 development, 31 frozen test). Every annotation is provisional. No audit summary is treated as an independently validated email. This is an evaluation fixture, not a production training set or an accuracy claim.

The benchmark reads the draft taxonomy and priority identifiers from `../knowledge-base/` without changing them. It never connects to Gmail, Wexia, a paid cloud API, or a server shell. The only live operation is an explicit local HTTP request to the configured Ollama SSH tunnel. `check-dataset` and pytest are offline. `check-models` calls `/api/tags` without inference. `run-live` sends one inference request at a time and does not pull or unload models.

**Synthetic-only boundary (Phase 4.2.2).** Every live-inference entry point (`runner.run`, `runner_v2.run_variant` in legacy and candidate modes, `run-live` including `--dataset-path`, `run-phase31`) refuses a dataset unless the SHA-256 of the exact bytes it parses is listed for that entry point and dataset kind in [`synthetic_dataset_registry.json`](synthetic_dataset_registry.json). The refusal happens before any HTTP client is created. A file name or a self-declared `provenance`/`synthetic_provisional` field is not accepted as proof. The three historical datasets are registered for the entry points their stored runs used, so historical runs remain reproducible. To use a new fictional dataset, add a registry entry with all review fields **and** its digest to `PINNED_REGISTRY_DIGESTS` in `tests/test_phase422_corrections.py`; both edits are reviewed together. Real or pseudonymised mail is never registered.

## Windows PowerShell setup

From the repository root:

```powershell
cd C:\Users\hp\Desktop\MailFlow
py -3 -m venv benchmarks\.venv
benchmarks\.venv\Scripts\python.exe -m pip install -e "benchmarks[test]"
benchmarks\.venv\Scripts\python.exe -m pytest benchmarks\tests -q
benchmarks\.venv\Scripts\mailflow-benchmark.exe check-dataset
```

If the virtual environment cannot reach PyPI, use an existing Python with `httpx`, `pydantic` v2 and `pytest` installed, set `$env:PYTHONPATH = "$PWD\benchmarks\src"`, and invoke `python -m mailflow_benchmark.cli ...`.

## Explicit live commands

The SSH tunnel should already expose Ollama at `http://127.0.0.1:11435`. Override it with `--endpoint http://127.0.0.1:PORT` or `MAILFLOW_OLLAMA_URL`.

```powershell
benchmarks\.venv\Scripts\mailflow-benchmark.exe check-models
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode smoke --keep-alive 30s
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode development --keep-alive 30s
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode benchmark --keep-alive 30s
```

The final command is the **full frozen test benchmark**. It is never started automatically. Use `--models qwen2.5:7b qwen2.5:14b`, `--repeats 2`, `--context-size 8192`, `--output-tokens 512`, `--timeout 180`, `--retries 1`, or `--output-dir PATH` as needed. All settings apply identically to every selected model. Smoke sends three representative development emails per available model, plus one cold-start load request. Development uses all 40 development emails; benchmark uses all 31 frozen test emails. Do not tune the prompt on the frozen split.

## Method

- `/api/tags` verifies model availability and supplies digests when present. Missing models are recorded and never downloaded.
- The same prompt template, Pydantic JSON schema, email fields, temperature 0, seed 42, `num_ctx=4096`, and `num_predict=512` are used for every model. A UTF-8 byte count gives a conservative upper bound on prompt text tokens before inference; `prompt_eval_count` is checked afterward. Ollama receives the JSON schema through its separate `format` field. A prompt overflow or generation length stop is reported as truncation, not silently scored.
- A first request per model records cold-start load and total latency. Warm measurements use subsequent requests. `keep_alive=30s` is short but may still occupy the shared GPU during and briefly after a model run. Run only in a suitable operational window and stop if production services show contention. The suite does not force unloads or perform parallel inference.
- HTTP timeouts and transient retries are explicit. Raw synthetic responses, failures, schema violations, unsupported evidence, unsupported references and truncations remain in `run.json` and CSV. Semantic scores use only grounded valid predictions; failure counts and rates are shown separately. This distinction prevents a failed request from looking like a correct classification.
- Evidence and references must be exact substrings of their named message fields. This catches fabricated values, though it is not a full semantic provenance check. No status of mail processing or Wexia mission completion exists in the schema.
- Reports contain category precision/recall/F1, micro/macro F1, primary and priority accuracy, P1 precision/recall, critical under-prioritization, priority confusion, action and review metrics, invalidity rates, per-category support, latency and token throughput. JSON, CSV and Markdown files are written under `benchmarks/reports/<mode>-<UTC timestamp>/` unless overridden.

## Limits

The fixture uses fictional identifiers, `.invalid` addresses and placeholder OTPs only. Case labels and rule interpretations still need employee review. Test scenarios are distinct from development scenarios, but 31 synthetic test messages are too few for reliable production P1 recall or rare-category estimates. No GPU telemetry is available through the Ollama API; the report says `unavailable`. Verify operational impact externally before any larger run. The benchmark does not make a production model decision; its candidate list only nominates models for evaluation against independently labeled messages.

## Phase 2 controlled variants

The original `prompt.py`, `schemas.py`, 71-case fixture and `smoke-20261127T205210Z` artifacts remain immutable. New experiments use `runner_v2.py` and record `variant`, transport, model digest, dataset/prompt/schema/rule hashes and request settings. `baseline` uses the original prompt and schema; `enhanced_prompt` uses compact provisional business guidance and the original schema; `simplified_schema` keeps that prompt and reduces the LLM response to ordered categories, priority, three-state action, review and reason; `hybrid` adds candidate reference extraction and priority guardrails. Only hybrid enables candidate business rules. A simplified response maps to application-facing fields with unavailable intents, flags, evidence and references rather than invented values.

The default transport is `/api/generate`. To isolate the message-role change, run `enhanced_prompt --transport chat` as a separate condition; the report records both the variant and transport. This sends an explicit system and user message through `/api/chat`. It is not the historical baseline.

The runner writes `progress.json` after each request. Resume a matching run with `--resume --output-dir PATH`; model digest and experiment hashes must match. A failed or unavailable model receives a record for every scheduled case. A network failure stops further inference and routes unattempted cases to operational failure records. Request timing includes warm-up, load duration, observed reloads, retry counts, client latency, generation duration and token counts. A warm-up request is **not** assumed to prove cold loading; `/api/ps` residency and observed load duration are reported separately.

End-to-end scores use every scheduled case. Invalid predictions contribute category false negatives and an INVALID/NO_PREDICTION priority column. P1 recall counts invalid P1 outputs as misses. Valid-only scores remain in the report for comparison. Unknown business action is a third annotation state. Macro-F1 averages the fixed set of categories with ground-truth support; unsupported categories are listed separately. No production model is recommended automatically.

Development challenge cases are in `data/development_challenge.json`; they are separate from the frozen fixture and include provisional contrast pairs. Candidate reference patterns and guardrails are controlled by `candidate_rules.json`, which is **benchmark-only** and does not enable production rules. The OTP bypass recognizes only clearly synthetic placeholders and avoids model inference for those messages.

From the project root after setup:

```powershell
benchmarks\.venv\Scripts\mailflow-benchmark.exe check-references
benchmarks\.venv\Scripts\mailflow-benchmark.exe recalculate-baseline
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode smoke --variant enhanced_prompt --keep-alive 10s
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode smoke --variant simplified_schema --keep-alive 10s
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode smoke --variant hybrid --keep-alive 10s
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode smoke --variant enhanced_prompt --transport chat --keep-alive 10s
```

Future **development-only** challenge run (do not use for frozen test tuning):

```powershell
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode development --dataset-kind challenge --variant hybrid --keep-alive 10s --retries 0 --output-dir C:\Users\hp\Desktop\MailFlow\benchmarks\reports\future-challenge-hybrid
```

Future frozen test run, after prompt and rule choices are frozen:

```powershell
benchmarks\.venv\Scripts\mailflow-benchmark.exe run-live --mode benchmark --dataset-kind original --variant hybrid --keep-alive 10s --retries 0 --output-dir C:\Users\hp\Desktop\MailFlow\benchmarks\reports\future-frozen-hybrid
```

Add `--resume` with the same `--output-dir` after an interrupted run. Review the saved `progress.json` and operational conditions before resuming. Frozen test execution remains a separate manual decision; do not tune prompt or candidate rules on its labels.

## Phase 3 development evaluation

Phase 3 reports are under `reports/phase3/`. The original 40 development cases and separate 30-case challenge suite are scored separately and together. `DATASET_QUALITY_REPORT.md` records provisional coverage and questionable labels without editing them. A uses the enhanced prompt with `/api/chat` and the complete schema. B uses `/api/generate` and the simplified schema. C is an offline replay of B with candidate extraction and priority rules; it issues no Ollama request. A versus B changes both transport and schema, so the comparison does not isolate either change.

The 27-row comparison CSV, confusion and category CSVs, full run JSON, exact request payloads, failure analysis, rule analysis and runtime hashes are in that directory. `phase3-report` rebuilds the aggregate report from the saved original/challenge A/B/C runs. It never calls Ollama. `replay-hybrid` checks the dataset, prompt, schema and rule hashes before deriving C from B, and writes a separate run.

To repeat **development** inference explicitly in PowerShell from the project root, after `pytest` and checking the shared server is available:

```powershell
$bench = "benchmarks\.venv\Scripts\mailflow-benchmark.exe"
$models = @('qwen2.5:7b','qwen2.5:14b','mistral-nemo:latest')
& $bench run-live --mode development --dataset-kind original --variant enhanced_prompt --transport chat --endpoint http://127.0.0.1:11435 --models $models --context-size 4096 --output-tokens 512 --keep-alive 10s --timeout 120 --retries 0 --output-dir benchmarks\reports\phase3-new\A-original
& $bench run-live --mode development --dataset-kind challenge --variant enhanced_prompt --transport chat --endpoint http://127.0.0.1:11435 --models $models --context-size 4096 --output-tokens 512 --keep-alive 10s --timeout 120 --retries 0 --output-dir benchmarks\reports\phase3-new\A-challenge
& $bench run-live --mode development --dataset-kind original --variant simplified_schema --transport generate --endpoint http://127.0.0.1:11435 --models $models --context-size 4096 --output-tokens 512 --keep-alive 10s --timeout 120 --retries 0 --output-dir benchmarks\reports\phase3-new\B-original
& $bench run-live --mode development --dataset-kind challenge --variant simplified_schema --transport generate --endpoint http://127.0.0.1:11435 --models $models --context-size 4096 --output-tokens 512 --keep-alive 10s --timeout 120 --retries 0 --output-dir benchmarks\reports\phase3-new\B-challenge
& $bench replay-hybrid --source-run benchmarks\reports\phase3-new\B-original\run.json --dataset-kind original --output-dir benchmarks\reports\phase3-new\C-original
& $bench replay-hybrid --source-run benchmarks\reports\phase3-new\B-challenge\run.json --dataset-kind challenge --output-dir benchmarks\reports\phase3-new\C-challenge
foreach ($split in @('original','challenge')) { foreach ($condition in @('A','B')) { & $bench export-payloads --source-run "benchmarks\reports\phase3-new\$condition-$split\run.json" --dataset-kind $split --output-dir "benchmarks\reports\phase3-new\$condition-$split" } }
& $bench phase3-report --output-dir benchmarks\reports\phase3-new
```

Use `--resume` with the identical settings and output directory after interruption. The final report command expects all six runs and the same three model identifiers; it rejects incomplete or failed runs. The export command verifies dataset and schema hashes and saves exact system/user prompts, JSON schema and request options.

Only after development decisions are frozen, a **separate manual frozen-test** command may be run. This command has not been executed in Phase 3:

```powershell
& $bench run-live --mode benchmark --dataset-kind original --variant simplified_schema --transport generate --endpoint http://127.0.0.1:11435 --models $models --context-size 4096 --output-tokens 512 --keep-alive 10s --timeout 120 --retries 0 --output-dir benchmarks\reports\future-frozen-test
```
