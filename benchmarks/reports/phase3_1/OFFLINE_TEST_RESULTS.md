# Offline test results

On 28 November 2026, the offline pytest suite completed **31/31 passing** tests. The original 26 tests passed before Phase 3.1 changes and remain passing.

The five new checks cover French/English numeric and alphanumeric authentication templates, reset links, quoted and mixed messages, negative claim/registration examples, independent review routing, an exact mocked /api/chat JSON payload and matching sanitized export, and a loaded competing-model stop before warm-up. No live inference is used by pytest.

The 14-case synthetic development file validated through the existing challenge loader. Existing 70-case review-policy replay and reference extraction were run without Ollama. The candidate request payload exports were reconstructed and checked against saved prompt hashes. Raw predictions, checkpoints, reports, and payloads were scanned for known fictional authentication secrets with zero matches in 29 machine artifacts.
