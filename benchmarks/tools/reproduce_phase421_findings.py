"""Reproduce the Codex Phase 4.2 review findings offline (fictional data only).

Usage (from the repository root):
    python -X utf8 benchmarks/tools/reproduce_phase421_findings.py [--src PATH_TO_benchmarks/src]

``--src`` lets the same probes run against an older copy of the source (for example the
``benchmarks/src`` extracted from a safety snapshot). The Ollama HTTP API is replaced by
``httpx.MockTransport``; nothing leaves the machine. Output is content-free: case IDs,
routes and booleans only. A probe "leaks" when a fictional secret string is found on a
surface; an absent leak on these probes says nothing about unknown secret formats.
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path


def mail(body="", *, subject="Suivi", quoted="", sender="test@exemple.invalid", attachment=""):
    return {"sender": sender, "subject": subject, "body": body,
            "quoted_history": quoted, "attachment_name": attachment}


# H1 — credential screening misses (Codex finding, High).
LEAK_PROBES = [
    ("H1a_short_api_key", mail("api_key: k3Y9x. Merci de traiter le devis D700201."), ["k3Y9x"]),
    ("H1b_short_basic", mail("Authorization: Basic YTpi Merci de traiter le devis D700202."), ["YTpi"]),
    ("H1c_short_bearer", mail("Authorization: Bearer q7Zt2 Merci de traiter le devis D700203."), ["q7Zt2"]),
    ("H1d_html_entity_fr_cue", mail("Votre code de v&eacute;rification : 914276. "
                                    "Merci de traiter le devis D700204."), ["914276"]),
    ("H1e_decomposed_accent_cue", mail("Votre code de vérification : 836154. "
                                       "Merci de traiter le devis D700205."), ["836154"]),
    ("H1f_two_credentials", mail("password=FictLongPass2026, pwd=b7x. Merci de traiter le devis D700206."),
     ["FictLongPass2026", "b7x"]),
]
# M1 — opaque-blob false positives (Codex finding, Medium). Text that must NOT be lost.
FP_PROBES = [
    ("M1a_dossier_reference", mail("Référence dossier : Xk7pQ2mN9vR4tL8wZ3bF6hJ1cD5gS0aE. "
                                   "Merci de traiter le devis D700207."), "Xk7pQ2mN9vR4tL8wZ3bF6hJ1cD5gS0aE"),
    ("M1b_attachment_filename", mail("Merci de traiter le devis D700208.",
                                     attachment="Rapport_Xk7pQ2mN9vR4tL8wZ3bF6hJ1cD5gS0aE.pdf"),
     "Xk7pQ2mN9vR4tL8wZ3bF6hJ1cD5gS0aE"),
]
# M2 — malformed input (Codex finding, Medium).
MALFORMED_SECRET = "604817"
MALFORMED_DIRECT = [("M2a_email_none", None), ("M2b_email_list", ["Votre code de connexion est 604817."])]
MALFORMED_RUNNER = {**mail(), "body": ["code 604817"]}  # short: Pydantic truncates long reprs


def _fixture(messages):
    return {"provenance": "Original synthetic development challenge; provisional", "cases": [{
        "id": f"CHAL-R421-{n:02d}", "scenario_id": f"CHAL-R421-{n:02d}", "split": "development",
        "annotation_status": "synthetic_provisional", "email": message,
        "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"], "priority": "P2",
                     "business_action_required": True, "requires_review": True}}
        for n, message in enumerate(messages)]}


def _client(httpx, OllamaClient, sent_raw):
    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        sent_raw.append(request.content.decode("utf-8"))
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "category_ids": ["CAT_DEVIS"], "priority": "P2", "business_action_required": True,
            "requires_review": False, "reason_fr": "Demande métier fictive."})},
            "done": True, "done_reason": "stop", "prompt_eval_count": 300, "eval_count": 30,
            "total_duration": 100000000, "load_duration": 0})
    client = OllamaClient("http://127.0.0.1:11435", 5, 0)
    client.http.close()
    client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
    return client


def _decoded(raw_bodies):
    """Decoded user-message text of each serialized request (catches JSON-escaped secrets)."""
    out = []
    for body in raw_bodies:
        payload = json.loads(body)
        out.append(json.dumps(payload, ensure_ascii=False) + "\n" + body)
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", default=str(Path(__file__).resolve().parents[1] / "src"))
    args = parser.parse_args()
    sys.path.insert(0, args.src)
    import httpx
    from mailflow_benchmark.config import Settings
    from mailflow_benchmark.ollama import OllamaClient
    from mailflow_benchmark.payload_export import export_payloads
    from mailflow_benchmark.runner_v2 import run_variant
    from mailflow_benchmark.security_candidate import screen_authentication

    report = {"source": args.src, "screen": {}, "runner": {}, "false_positive": {}, "malformed": {}}
    for case_id, message, secrets in LEAK_PROBES:
        result = screen_authentication(message)
        text = json.dumps(result.email, ensure_ascii=False)
        report["screen"][case_id] = {"route": result.route,
                                     "secret_in_sanitized_email": any(s in text for s in secrets)}
    for case_id, message, keep in FP_PROBES:
        result = screen_authentication(message)
        report["false_positive"][case_id] = {
            "route": result.route, "reference_preserved_in_screen_output": keep in json.dumps(result.email)}

    secrets = sorted({s for _, _, group in LEAK_PROBES for s in group})
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        dataset = tmp / "r421.json"
        dataset.write_text(json.dumps(_fixture([m for _, m, _ in LEAK_PROBES]), ensure_ascii=False), encoding="utf-8")
        sent_raw: list[str] = []
        client = _client(httpx, OllamaClient, sent_raw)
        settings = replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s", retries=0)
        log_stream = io.StringIO()
        handler = logging.StreamHandler(log_stream)
        logging.getLogger().addHandler(handler)
        logging.getLogger().setLevel(logging.DEBUG)
        out, err = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                run = run_variant("development", settings, "simplified_schema", transport="chat",
                                  dataset_kind="challenge", client=client, candidate_phase31=True,
                                  checkpoint=tmp / "progress.json")
                export_payloads(run, dataset, tmp / "payloads")
        finally:
            client.http.close()
            logging.getLogger().removeHandler(handler)
        surfaces = {
            "model_requests": _decoded(sent_raw[1:]),
            "checkpoint": (tmp / "progress.json").read_text(encoding="utf-8"),
            "prompts_jsonl": (tmp / "payloads" / "prompts.jsonl").read_text(encoding="utf-8"),
            "console": out.getvalue() + err.getvalue(),
            "logs": log_stream.getvalue(),
        }
        by_case = {item["case_id"]: item for item in run["models"][0]["predictions"]}
        for n, (case_id, _, group) in enumerate(LEAK_PROBES):
            item = by_case[f"CHAL-R421-{n:02d}"]
            row = {"status": item["status"], "route": item.get("security", {}).get("route")}
            for name, text in surfaces.items():
                row[f"leak_{name}"] = any(s in text for s in group)
            report["runner"][case_id] = row
        report["runner_summary"] = {
            "requests_after_warmup": len(sent_raw) - 1,
            "cases_with_secret_in_model_request": sum(r["leak_model_requests"] for r in report["runner"].values()),
            "cases_with_secret_in_prompts_jsonl": sum(r["leak_prompts_jsonl"] for r in report["runner"].values()),
            "any_secret_any_surface": any(s in t for t in surfaces.values() for s in secrets),
        }

        for case_id, value in MALFORMED_DIRECT:
            try:
                result = screen_authentication(value)
                report["malformed"][case_id] = {"outcome": "returned", "route": result.route,
                                                "secret_in_output": MALFORMED_SECRET in repr(result)}
            except Exception as exc:  # noqa: BLE001 - the probe records any failure mode
                report["malformed"][case_id] = {"outcome": "raised", "exception": type(exc).__name__,
                                                "secret_in_exception": MALFORMED_SECRET in str(exc)}
        bad = tmp / "malformed.json"
        bad.write_text(json.dumps(_fixture([MALFORMED_RUNNER, mail("Merci de traiter le devis D700210.")]),
                                  ensure_ascii=False), encoding="utf-8")
        sent_raw2: list[str] = []
        client = _client(httpx, OllamaClient, sent_raw2)
        out2, err2 = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out2), redirect_stderr(err2):
                run2 = run_variant("development", replace(settings, dataset=bad), "simplified_schema",
                                   transport="chat", dataset_kind="challenge", client=client,
                                   candidate_phase31=True, checkpoint=tmp / "malformed_progress.json")
            items = run2["models"][0]["predictions"]
            report["malformed"]["M2c_runner_list_body"] = {
                "outcome": "returned", "statuses": [x["status"] for x in items],
                "secret_in_requests": MALFORMED_SECRET in "".join(sent_raw2),
                "secret_in_run_or_checkpoint": MALFORMED_SECRET in json.dumps(run2, ensure_ascii=False)
                or MALFORMED_SECRET in (tmp / "malformed_progress.json").read_text(encoding="utf-8"),
                "secret_in_console": MALFORMED_SECRET in out2.getvalue() + err2.getvalue()}
        except Exception as exc:  # noqa: BLE001
            chain = []
            current = exc
            while current is not None:
                chain.append(str(current))
                current = current.__cause__ or current.__context__
            report["malformed"]["M2c_runner_list_body"] = {
                "outcome": "raised", "exception": type(exc).__name__,
                "secret_in_exception_or_chain": any(MALFORMED_SECRET in text for text in chain)}
        finally:
            client.http.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
