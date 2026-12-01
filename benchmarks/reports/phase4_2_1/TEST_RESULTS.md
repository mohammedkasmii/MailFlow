# Phase 4.2.1 — offline test evidence (30 November 2026)

All runs offline: no network, no Ollama, no GPU, no Gmail, no paid API. The Ollama HTTP API is replaced by `httpx.MockTransport`. Python 3.14, pytest 9.1.1, pydantic 2.13.4, httpx 0.28.1. Windows default code page: cp1252. All data is fictional.

## Results

| Run | What | Result |
|---|---|---|
| Before fixes | Codex probes through the real runner (`REPRODUCTION_BEFORE.json`) | 6/6 credential probes reached the serialized `/api/chat` request **and** `prompts.jsonl`; 2/2 references removed; `None`/list message → `AttributeError`; list body → `ValidationError` whose text contains the fictional code |
| Before fixes | 39 screen-level cases of the new suite against the pre-4.2.1 screen (`SCREEN_CASES_BEFORE.json`) | **35 failed**, 4 passed |
| Before fixes | Historical export re-generation (`HISTORICAL_EXPORTS_BEFORE.json`) | 7/7 runs content-identical (Phase 3: pre-existing reason-label drift on one bypassed case per run) |
| After fixes | Codex probes (`REPRODUCTION_AFTER.json`) | 0 secrets on any surface; references preserved or held unchanged; malformed input held, no exception |
| After fixes | 39 screen-level cases (`SCREEN_CASES_AFTER.json`) | 0 failed |
| After fixes | Full suite, Windows default encoding (`locale cp1252`, `utf8_mode 0`) | **134 passed** (77 existing + 57 new) |
| After fixes | Full suite, UTF-8 mode (`utf8_mode 1`) | **134 passed** |
| After fixes | Historical export re-generation (`HISTORICAL_EXPORTS_AFTER.json`) | 7/7 identical to before; 0 records withheld; 0 content differences |

## Expectation changes in the Phase 4.2 suite (`test_phase42_security_regression.py`)

| Case | Phase 4.2 expectation | Phase 4.2.1 expectation | Reason |
|---|---|---|---|
| `base64_blob` | redact (blob removed) | review, `opaque_content_unverified` (content kept, no inference) | Codex Medium: opaque runs must not be silently removed |
| `mot_de_passe_prose` | pass unchanged | redact (`oublié` removed) | Explicit indicator + separator redacts any value; documented conservative false positive |
| `otp_spaced_digits` | review, `uncertain_authentication` | review, `incomplete_sanitization` | Still held; the first digit is now redacted as the cue's value and the residual spaced digits hold the message |
| end-to-end secret list | — | adds the base64 blob | The blob case moved from REDACT to REVIEW |

## Reproduce (from the repository root, Git Bash)

```bash
export PYTHONDONTWRITEBYTECODE=1
# Test suite, default Windows encoding, then UTF-8 mode
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
PYTHONUTF8=1 PYTHONPATH=benchmarks/src python -m pytest benchmarks/tests -q -p no:cacheprovider
# Codex probes through the runner, mocked transport (content-free JSON on stdout)
python -X utf8 benchmarks/tools/reproduce_phase421_findings.py
# Historical exports re-generated in a temp dir and compared with stored prompts.jsonl
python -X utf8 benchmarks/tools/verify_historical_exports.py
# Screen-level cases against any copy of security_candidate.py
python -X utf8 benchmarks/tools/compare_screen_versions.py benchmarks/src/mailflow_benchmark/security_candidate.py
```

**Before state.** Extract the pre-4.2.1 source from the safety snapshot into an empty folder outside the repository and point the tools at it:

```bash
mkdir -p /tmp/pre421 && tar -xzf ~/MailFlow-safety-snapshots/MailFlow-pre-phase-4.2.1-20261130T2204Z.tar.gz -C /tmp/pre421 MailFlow
python -X utf8 benchmarks/tools/reproduce_phase421_findings.py --src /tmp/pre421/MailFlow/benchmarks/src
python -X utf8 benchmarks/tools/compare_screen_versions.py /tmp/pre421/MailFlow/benchmarks/src/mailflow_benchmark/security_candidate.py
```

The probe tool is new in 4.2.1 and therefore not in the snapshot; run the repository copy with `--src`. Expected pre-4.2.1 `security_candidate.py` SHA-256: `2a5db28f476c1b7fa70462b0729817426237020d00c5a1ad107951c6fa56bb1e`.
