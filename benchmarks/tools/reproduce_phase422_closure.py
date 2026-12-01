"""Reproduce the Codex Phase 4.2.2 review findings offline (fictional data only).

Usage (repository root):
    python -X utf8 benchmarks/tools/reproduce_phase422_closure.py [--src PATH_TO_benchmarks/src]

C1: escaped or raw control characters inside a credential label, through the candidate runner
(mocked HTTP) and the prompt export. R1: a registry entry whose scope is broadened while its
digest set is unchanged. Output is content-free: probe IDs, statuses and booleans.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import replace
from pathlib import Path


def mail(body):
    return {"sender": "test@exemple.invalid", "subject": "Suivi", "body": body,
            "quoted_history": "", "attachment_name": ""}


# Python "\\u0000" is the six characters \u0000 typed into the email; "\x00" is a raw NUL.
CONTROL_PROBES = [
    ("C1a_codex_escaped_nul", mail("api_key\\u0000=abc123 Merci de traiter le devis D700501."), "abc123"),
    ("C1b_codex_escaped_backspace", mail("api_key\\u0008=abc456 Merci de traiter le devis D700502."), "abc456"),
    ("C1c_escaped_escape_char", mail("api_key\\x1b=abc789 Merci de traiter le devis D700503."), "abc789"),
    ("C1d_escaped_c1_control", mail("api_key\\u0085=abd012 Merci de traiter le devis D700504."), "abd012"),
    ("C1e_escaped_delete", mail("api_key\\u007f=abd345 Merci de traiter le devis D700505."), "abd345"),
    ("C1f_raw_nul", mail("api_key\x00=abd678 Merci de traiter le devis D700506."), "abd678"),
]
FORMATTING_PROBE = ("F1_newline_tab_preserved", mail("Merci de traiter\tle devis D700507.\nCordialement."))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", default=str(Path(__file__).resolve().parents[1] / "src"))
    args = parser.parse_args()
    sys.path.insert(0, args.src)
    import httpx
    import mailflow_benchmark.runner_v2 as runner_v2
    from mailflow_benchmark import synthetic_boundary
    from mailflow_benchmark.config import Settings
    from mailflow_benchmark.ollama import OllamaClient
    from mailflow_benchmark.payload_export import export_payloads

    sent: list[str] = []

    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        sent.append(request.content.decode("utf-8"))
        content = json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2", "business_action_required": True,
                              "requires_review": False, "reason_fr": "Demande métier fictive."})
        return httpx.Response(200, json={"message": {"content": content}, "done": True, "done_reason": "stop",
                                         "prompt_eval_count": 300, "eval_count": 30,
                                         "total_duration": 100000000, "load_duration": 0})

    report: dict = {"source": args.src}
    probes = CONTROL_PROBES + [(FORMATTING_PROBE[0], FORMATTING_PROBE[1], None)]
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        dataset = tmp / "c1.json"
        dataset.write_text(json.dumps({
            "provenance": "Original synthetic development challenge; provisional",
            "cases": [{"id": f"CHAL-C422-{n:03d}", "scenario_id": f"CHAL-C422-{n:03d}", "split": "development",
                       "annotation_status": "synthetic_provisional", "email": message,
                       "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"],
                                    "priority": "P2", "business_action_required": True, "requires_review": True}}
                      for n, (_, message, _) in enumerate(probes)]}, ensure_ascii=False), encoding="utf-8")
        client = OllamaClient("http://127.0.0.1:11435", 5, 0)
        client.http.close()
        client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
        try:
            run = runner_v2.run_variant(
                "development", replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s",
                                       retries=0),
                "simplified_schema", transport="chat", dataset_kind="challenge", client=client,
                candidate_phase31=True, checkpoint=tmp / "progress.json",
                registry=synthetic_boundary.SyntheticRegistry.for_test_fixture(dataset, "challenge"))
        finally:
            client.http.close()
        export_payloads(run, dataset, tmp / "payloads")
        exported = (tmp / "payloads" / "prompts.jsonl").read_text(encoding="utf-8")
        requests = "\n".join(s + json.dumps(json.loads(s), ensure_ascii=False) for s in sent[1:])
        items = {x["case_id"]: x for x in run["models"][0]["predictions"]}
        report["C1_controls"] = {}
        for n, (probe, _, secret) in enumerate(probes):
            item = items[f"CHAL-C422-{n:03d}"]
            row = {"status": item["status"], "route": item.get("security", {}).get("route")}
            if secret:
                row.update(secret_in_request=secret in requests, secret_in_prompts_jsonl=secret in exported)
            else:
                row["sent_with_newline_and_tab"] = "\\t" in requests and "D700507" in requests
            report["C1_controls"][probe] = row

        # R1: broaden one entry's scope without changing the digest set.
        data = json.loads(synthetic_boundary.REGISTRY_PATH.read_text(encoding="utf-8"))
        entry = next(e for e in data["datasets"] if e["file"].endswith("phase31_synthetic.json"))
        entry["entry_points"] = sorted(set(entry["entry_points"]) | {"runner_v2_legacy"})
        broadened = tmp / "broadened.json"
        broadened.write_text(json.dumps(data), encoding="utf-8")
        duplicate = json.loads(synthetic_boundary.REGISTRY_PATH.read_text(encoding="utf-8"))
        duplicate["datasets"].append(dict(duplicate["datasets"][0], dataset_kinds=["challenge"]))
        duplicated = tmp / "duplicate.json"
        duplicated.write_text(json.dumps(duplicate), encoding="utf-8")
        report["R1_registry"] = {}
        for probe, path in (("R1a_broadened_scope", broadened), ("R1b_duplicate_digest", duplicated)):
            try:
                synthetic_boundary.SyntheticRegistry.load(path)
                report["R1_registry"][probe] = {"accepted_by_loader": True}
            except Exception as exc:  # noqa: BLE001
                report["R1_registry"][probe] = {"accepted_by_loader": False, "exception": type(exc).__name__}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
