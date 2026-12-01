# Phase 4.2.2 — offline test evidence (30 November 2026)

Offline only: `httpx.MockTransport` replaces Ollama (inside the CLI too, by patching the client class). No network, GPU, Gmail, Workspace Studio or paid API. Fictional data only. Python 3.14, pytest 9.1.1, pydantic 2.13.4, httpx 0.28.1.

## Probes (`benchmarks/tools/reproduce_phase422_findings.py`)

| Probe | Before (pre-4.2.2 snapshot source) | After |
|---|---|---|
| E1 — 6 escape forms (`api_key`, `vérification`, `\\u005f`, `\u005f`, `&#92;u005f`, `\x5f`) through candidate runner + export | 6/6: gate route `pass`; secret in serialized `/api/chat` body **and** `prompts.jsonl` | 6/6: route `redact`; secret on neither surface |
| E2a — free-text case ID (`api_key=…`) + invalid category, registered fixture, through `run_variant` | `ValueError`; ID in exception/traceback | `DatasetValidationError` by position; ID absent from exception, traceback, console, logs, progress; 0 provider requests |
| E2b — code-shaped ID (`DEV-…`) + invalid category | `ValueError`; ID in exception/traceback | Same as E2a: content-free |
| E3 — arbitrary self-declared `synthetic_provisional` file: `runner_v2` legacy, `runner.run` (v1), CLI `run-live --dataset-path` | All three ran; 2 / 4 / 2 provider requests; fictional key sent | All three refused (`UnregisteredDatasetError`; CLI exit 2); **0 provider requests** (none, including `/api/tags`) |

Files: `REPRODUCTION_BEFORE.json`, `REPRODUCTION_AFTER.json`. The "before" run used `benchmarks/` and `knowledge-base/` extracted from `MailFlow-pre-phase-4.2.2-20261130T2256Z.tar.gz` (reports excluded) and `--src` pointing at it.

## Suite

| Run | Result |
|---|---|
| Windows default encoding (`cp1252`, `utf8_mode 0`) | **177 passed** (134 existing + 43 new in `test_phase422_corrections.py`) |
| UTF-8 mode (`utf8_mode 1`) | **177 passed** |

The new test file cannot be collected against the pre-fix source (it imports `synthetic_boundary`, which did not exist); the before-state evidence is the probe output above.

## Changed test setup (no assertion changed)

Seven `run_variant` calls (corrected in the Phase 4.2.2 closure; originally stated as eight) on **temporary fixture files** now pass `registry=SyntheticRegistry.for_test_fixture(dataset, "challenge")`. Without it, the new boundary refuses them (`UnregisteredDatasetError`), which is the intended behaviour:

- `test_phase31_security_review.py`: 2 calls;
- `test_phase42_security_regression.py`: 1 call;
- `test_phase421_security_corrections.py`: 3 calls;
- `test_runner_v2.py`: 1 call;
- the Phase 3.1 `synthetic` test call already uses the registered `data/phase31_synthetic.json` and is unchanged.

## Historical exports (`benchmarks/tools/verify_historical_exports.py`)

7/7 regenerated (`HISTORICAL_EXPORTS_AFTER.json`): Phase 3.1 ×3 byte-identical; Phase 3 ×4 content-identical. 0 records withheld, 0 content differences.

**Reported separately — pre-existing reason-label drift.** One bypassed record per Phase 3 run (CHAL-025 or DEV-030, three models each) carries `"synthetic OTP screen"` in the stored file versus `"security_bypass"` from today's exporter. It contains no prompt content, reproduces with the pre-4.2 source and predates Phases 4.2–4.2.2.

## Reproduce (repository root, Git Bash)

```bash
export PYTHONDONTWRITEBYTECODE=1
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
python -X utf8 benchmarks/tools/reproduce_phase422_findings.py
mkdir -p /tmp/pre422 && tar -xzf ~/MailFlow-safety-snapshots/MailFlow-pre-phase-4.2.2-20261130T2256Z.tar.gz -C /tmp/pre422 --exclude='MailFlow/benchmarks/reports' MailFlow/benchmarks MailFlow/knowledge-base
python -X utf8 benchmarks/tools/reproduce_phase422_findings.py --src /tmp/pre422/MailFlow/benchmarks/src
python -X utf8 benchmarks/tools/verify_historical_exports.py
python -X utf8 tools/validate_knowledge_base.py
python -X utf8 tools/check_docs_consistency.py
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
```
