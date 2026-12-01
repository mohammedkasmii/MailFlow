# Phase 4.2 — offline test evidence (30 November 2026)

All runs offline: no network, no Ollama, no GPU, no Gmail. The Ollama HTTP API is replaced by `httpx.MockTransport`. Python 3.14, pytest 9.1.1, pydantic 2.13.4, httpx 0.28.1. Windows default code page: cp1252.

## Results

| Run | Suite | Encoding | Result |
|---|---|---|---|
| Before | 37 existing tests | Windows default (cp1252) | **35 passed, 2 failed** — `test_exact_outgoing_ollama_payload_is_sanitized`, `test_counterexamples_exact_outbound_payload_and_manual_review` (test read UTF-8 file without `encoding=`) |
| Before | 37 existing tests | UTF-8 mode | 37 passed |
| Before | 40 new Phase 4.2 tests vs **pre-fix** screen | — | **20 failed, 20 passed** (see below) |
| After | 77 tests (37 existing + 40 new) | Windows default (cp1252) | **77 passed** |
| After | 77 tests | UTF-8 mode | **77 passed** |

The "before vs pre-fix screen" run used the original `security_candidate.py` extracted from the safety snapshot (SHA-256 `ea920ea9…3659c`, identical to the pre-edit file) in a separate test folder, because `benchmarks/tests/conftest.py` prepends the repo's `src` to `sys.path`.

### The 20 failures against the pre-fix screen

| Group | Cases | Old behaviour |
|---|---|---|
| Secret reached the model payload | multi_otp_list, fr_otp_usage_unique, fr_code_validation, jwt_unlabelled, access_token_url, access_token_kv, api_key_kv, basic_auth, pem_block, base64_blob (route `pass`); bearer_wrapped (route `redact`, wrapped tail kept); bidi_override, unterminated_pem, api_key_without_business (route `pass`) | **14 leaks** |
| Unsupported format forwarded as text | list_field (route `redact`; secret itself was redacted) | 1 |
| Already fail-closed; only the new rule name is asserted | otp_zero_width, otp_html_entities, bytes_field (route `review`) | 3 |
| Behaviour tests | None fields became the text "None"; end-to-end leak check | 2 |

## Reproduce (from the repository root)

```bash
# Git Bash. Default Windows encoding:
env -u PYTHONUTF8 PYTHONPATH=benchmarks/src PYTHONDONTWRITEBYTECODE=1 python -m pytest benchmarks/tests -q -p no:cacheprovider
# UTF-8 mode:
PYTHONUTF8=1 PYTHONPATH=benchmarks/src PYTHONDONTWRITEBYTECODE=1 python -m pytest benchmarks/tests -q -p no:cacheprovider
```

```powershell
# PowerShell equivalents
Remove-Item Env:PYTHONUTF8 -ErrorAction SilentlyContinue; $env:PYTHONPATH="benchmarks\src"; python -m pytest benchmarks\tests -q -p no:cacheprovider
$env:PYTHONUTF8="1"; python -m pytest benchmarks\tests -q -p no:cacheprovider
```

To reproduce the "before" run against the old screen: extract `./benchmarks/src/mailflow_benchmark/security_candidate.py` from `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.2-20261130T2126Z.tar.gz` into a copy of `benchmarks/src`, copy `test_phase42_security_regression.py` into an empty folder with a `conftest.py` that inserts that copy on `sys.path`, and run pytest there.

## Historical artifacts

`HISTORICAL_ARTIFACT_SHA256.txt` lists 161 files (benchmark datasets including the frozen set, all Phase 1–3.1 and smoke reports, evaluation dataset, Gemini originals, smoke analysis, GPU CSV). All 161 were byte-identical to the pre-edit snapshot. Verify:

```bash
sha256sum -c --quiet benchmarks/reports/phase4_2/HISTORICAL_ARTIFACT_SHA256.txt && echo ALL-MATCH
```
