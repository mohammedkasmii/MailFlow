"""Reproduce the Codex Phase 4.2.1 review findings offline (fictional data only).

Usage (repository root):
    python -X utf8 benchmarks/tools/reproduce_phase422_findings.py [--src PATH_TO_benchmarks/src]

The Ollama HTTP API is replaced by ``httpx.MockTransport`` (also inside the CLI, by patching the
client class); nothing leaves the machine. Output is content-free: probe IDs and booleans.
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import sys
import tempfile
import traceback
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path


def mail(body="", *, subject="Suivi", attachment=""):
    return {"sender": "test@exemple.invalid", "subject": subject, "body": body,
            "quoted_history": "", "attachment_name": attachment}


# E1 — literal escape sequences (Codex High). Python source "\\u005f" is the 6 characters _.
ESCAPE_PROBES = [
    ("E1a_unicode_escape_key", mail("api\\u005fkey=abc123 Merci de traiter le devis D700301."), "abc123"),
    ("E1b_unicode_escape_cue", mail("Votre code de v\\u00e9rification : 654321. Merci de traiter le devis D700302."),
     "654321"),
    ("E1c_double_backslash", mail("api\\\\u005fkey=nest01 Merci de traiter le devis D700303."), "nest01"),
    ("E1d_escaped_backslash", mail("api\\u005cu005fkey=nest02 Merci de traiter le devis D700304."), "nest02"),
    ("E1e_html_then_unicode", mail("api&#92;u005fkey=nest03 Merci de traiter le devis D700305."), "nest03"),
    ("E1f_hex_escape", mail("api\\x5fkey=hexx04 Merci de traiter le devis D700306."), "hexx04"),
]
ID_SECRET = "zz77Q"


def _case(n, email, *, prefix="CHAL-P422", split="development", category="CAT_DEVIS", case_id=None):
    return {"id": case_id or f"{prefix}-{n:03d}", "scenario_id": f"{prefix}-{n:03d}", "split": split,
            "annotation_status": "synthetic_provisional", "email": email,
            "expected": {"primary_category_id": category, "category_ids": [category], "priority": "P2",
                         "business_action_required": True, "requires_review": True}}


def challenge(emails):
    return {"provenance": "Original synthetic development challenge; provisional",
            "cases": [_case(n, e) for n, e in enumerate(emails)]}


def original(emails, *, bad_index=None, bad_id=None):
    cases = [_case(n, e, prefix="DEV", split="development" if n < 40 else "test",
                   case_id=bad_id if n == bad_index else None,
                   category="CAT_INCONNUE" if n == bad_index else "CAT_DEVIS")
             for n, e in enumerate(emails)]
    return {"provenance": "Original synthetic examples; provisional, not independently validated", "cases": cases}


def make_client(httpx, OllamaClient, sent):
    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"},
                                                        {"name": "qwen2.5:7b", "digest": "fake7"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        sent.append(request.content.decode("utf-8"))
        content = json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2",
                              "business_action_required": True, "requires_review": False,
                              "reason_fr": "Demande métier fictive."})
        return httpx.Response(200, json={"message": {"content": content}, "response": content, "done": True,
                                         "done_reason": "stop", "prompt_eval_count": 300, "eval_count": 30,
                                         "total_duration": 100000000, "load_duration": 0})
    client = OllamaClient("http://127.0.0.1:11435", 5, 0)
    client.http.close()
    client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
    return client


def views(bodies):
    return "\n".join(b + "\n" + json.dumps(json.loads(b), ensure_ascii=False) for b in bodies)


def chain_text(exc):
    return "".join(traceback.format_exception(exc))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", default=str(Path(__file__).resolve().parents[1] / "src"))
    args = parser.parse_args()
    sys.path.insert(0, args.src)
    import httpx
    import mailflow_benchmark.runner_v2 as runner_v2
    from mailflow_benchmark import cli
    from mailflow_benchmark.config import Settings
    from mailflow_benchmark.ollama import OllamaClient
    from mailflow_benchmark.payload_export import export_payloads
    from mailflow_benchmark.runner import run as run_v1

    report: dict = {"source": args.src}
    settings14 = replace(Settings(), models=("qwen2.5:14b",), keep_alive="10s", retries=0)
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        # --- E1: escapes through the candidate runner and export ---
        dataset = tmp / "e1.json"
        dataset.write_text(json.dumps(challenge([m for _, m, _ in ESCAPE_PROBES]), ensure_ascii=False), encoding="utf-8")
        sent: list[str] = []
        client = make_client(httpx, OllamaClient, sent)
        kwargs = {}
        if hasattr(runner_v2, "SyntheticRegistry"):  # post-fix: explicit registration of this temp fixture
            kwargs["registry"] = runner_v2.SyntheticRegistry.for_test_fixture(dataset, "challenge")
        try:
            run = runner_v2.run_variant("development", replace(settings14, dataset=dataset), "simplified_schema",
                                        transport="chat", dataset_kind="challenge", client=client,
                                        candidate_phase31=True, checkpoint=tmp / "e1_progress.json", **kwargs)
        finally:
            client.http.close()
        export_payloads(run, dataset, tmp / "e1_payloads")
        exported = (tmp / "e1_payloads" / "prompts.jsonl").read_text(encoding="utf-8")
        statuses = {x["case_id"]: (x["status"], x.get("security", {}).get("route"))
                    for x in run["models"][0]["predictions"]}
        report["E1_escapes"] = {
            probe: {"status": statuses[f"CHAL-P422-{n:03d}"][0], "gate_route": statuses[f"CHAL-P422-{n:03d}"][1],
                    "secret_in_request": secret in views(sent[1:]),
                    "secret_in_prompts_jsonl": secret in exported}
            for n, (probe, _, secret) in enumerate(ESCAPE_PROBES)}

        # --- E2: content-bearing validation exception (dataset registered so validation runs) ---
        # E2a: free-text ID (Codex's case); E2b: ID shaped like a normal code, checked after validate_cases.
        report["E2_dataset_id_in_exception"] = {}
        for probe, bad_id, secret in (("E2a_free_text_id", f"api_key={ID_SECRET}", ID_SECRET),
                                      ("E2b_code_shaped_id", "DEV-ZZ77Q9", "ZZ77Q9")):
            bad = tmp / f"{probe}.json"
            bad.write_text(json.dumps(original([mail(f"Merci de traiter le devis D7004{n:02d}.") for n in range(60)],
                                               bad_index=5, bad_id=bad_id)), encoding="utf-8")
            kwargs = {}
            if hasattr(runner_v2, "SyntheticRegistry"):
                kwargs["registry"] = runner_v2.SyntheticRegistry.for_test_fixture(bad, "original")
            sent2: list[str] = []
            client = make_client(httpx, OllamaClient, sent2)
            log_stream = io.StringIO()
            handler = logging.StreamHandler(log_stream)
            logging.getLogger().addHandler(handler)
            out, err = io.StringIO(), io.StringIO()
            outcome: dict[str, object] = {}
            progress = tmp / f"{probe}_progress.json"
            try:
                with redirect_stdout(out), redirect_stderr(err):
                    runner_v2.run_variant("development", replace(settings14, dataset=bad), "simplified_schema",
                                          transport="chat", client=client, checkpoint=progress, **kwargs)
                outcome["raised"] = False
            except Exception as exc:  # noqa: BLE001
                outcome.update(raised=True, exception=type(exc).__name__,
                               secret_in_exception_or_traceback=secret in chain_text(exc))
            finally:
                client.http.close()
                logging.getLogger().removeHandler(handler)
            outcome.update(secret_in_console=secret in out.getvalue() + err.getvalue(),
                           secret_in_logs=secret in log_stream.getvalue(),
                           secret_in_progress=progress.exists() and secret in progress.read_text(encoding="utf-8"),
                           provider_requests=len(sent2))
            report["E2_dataset_id_in_exception"][probe] = outcome

        # --- E3: legacy entry points accept an arbitrary self-declared synthetic file ---
        secret3 = "LEG4cy9"
        arbitrary = tmp / "arbitrary.json"
        arbitrary.write_text(json.dumps(challenge([mail(f"api_key: {secret3} Merci de traiter le devis D700310.")])),
                             encoding="utf-8")
        e3: dict[str, dict[str, object]] = {}
        sent3: list[str] = []
        client = make_client(httpx, OllamaClient, sent3)
        try:
            runner_v2.run_variant("development", replace(settings14, dataset=arbitrary), "simplified_schema",
                                  transport="chat", dataset_kind="challenge", client=client)
            e3["runner_v2_legacy"] = {"refused": False}
        except Exception as exc:  # noqa: BLE001
            e3["runner_v2_legacy"] = {"refused": True, "exception": type(exc).__name__}
        finally:
            client.http.close()
        e3["runner_v2_legacy"].update(provider_requests=len(sent3), secret_sent=secret3 in views(sent3))

        arbitrary_v1 = tmp / "arbitrary_v1.json"
        arbitrary_v1.write_text(json.dumps(original(
            [mail(f"api_key: {secret3} devis D7005{n:02d}.") for n in range(60)])), encoding="utf-8")
        sent4: list[str] = []
        client = make_client(httpx, OllamaClient, sent4)
        try:
            run_v1("smoke", replace(Settings(), models=("qwen2.5:7b",), dataset=arbitrary_v1, retries=0), client)
            e3["runner_v1"] = {"refused": False}
        except Exception as exc:  # noqa: BLE001
            e3["runner_v1"] = {"refused": True, "exception": type(exc).__name__}
        finally:
            client.http.close()
        e3["runner_v1"].update(provider_requests=len(sent4), secret_sent=secret3 in views(sent4))

        sent5: list[str] = []
        original_client = runner_v2.OllamaClient
        runner_v2.OllamaClient = lambda *a, **k: make_client(httpx, OllamaClient, sent5)  # type: ignore[assignment]
        argv = sys.argv
        sys.argv = ["mailflow-benchmark", "run-live", "--mode", "development", "--variant", "simplified_schema",
                    "--dataset-kind", "challenge", "--dataset-path", str(arbitrary), "--models", "qwen2.5:14b",
                    "--retries", "0", "--output-dir", str(tmp / "cli_out")]
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                cli.main()
            e3["cli_run_live_dataset_path"] = {"refused": False}
        except SystemExit as exc:
            e3["cli_run_live_dataset_path"] = {"refused": exc.code not in (0, None), "exit_code": exc.code}
        except Exception as exc:  # noqa: BLE001
            e3["cli_run_live_dataset_path"] = {"refused": True, "exception": type(exc).__name__}
        finally:
            sys.argv = argv
            runner_v2.OllamaClient = original_client
        e3["cli_run_live_dataset_path"].update(provider_requests=len(sent5), secret_sent=secret3 in views(sent5))
        report["E3_legacy_entry_points"] = e3
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
