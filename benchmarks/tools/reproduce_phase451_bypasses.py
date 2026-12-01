#!/usr/bin/env python3
"""Reproduce Codex's three Phase 4.5.1 findings with mocked HTTP only (no network, fictional data).

Usage:
    python -X utf8 benchmarks/tools/reproduce_phase451_bypasses.py                       # current tree
    python -X utf8 benchmarks/tools/reproduce_phase451_bypasses.py --root <EXTRACTED_SNAPSHOT>/MailFlow
        # same probes against the pre-Phase-4.5.2 snapshot (expect the bypasses to succeed there)

Prints one JSON object. For each probe: requests the mock received and the ledger events written.
  A. no-op budget hook on a live-mode client          (Codex High: reservation bypass)
  B. injected in-memory registry obtains a live grant  (Codex High: registry bypass)
  C. smoke continues after a failed first request      (Codex Medium)
Every HTTP client the adapter creates is replaced by an httpx.MockTransport; a fake key is set in-process.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import inspect
import json
import os
import sys
import tempfile
from pathlib import Path


def load(root: Path):
    sys.path.insert(0, str(root / "benchmarks" / "src"))
    sys.path.insert(0, str(root / "benchmarks" / "tools"))
    mods = {name: importlib.import_module(name) for name in (
        "mailflow_benchmark.synthetic_boundary", "mailflow_benchmark.gemini.adapter",
        "mailflow_benchmark.gemini.budget", "mailflow_benchmark.gemini.config",
        "mailflow_benchmark.gemini.execution", "mailflow_benchmark.gemini.harness", "run_gemini_smoke")}
    return mods


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    root = parser.parse_args().root.resolve()
    os.environ["GEMINI_API_KEY"] = "fake-probe-key-not-a-secret"
    m = load(root)
    import httpx
    sb, ad, bu = m["mailflow_benchmark.synthetic_boundary"], m["mailflow_benchmark.gemini.adapter"], m["mailflow_benchmark.gemini.budget"]
    cf, ex, ha, sm = (m["mailflow_benchmark.gemini.config"], m["mailflow_benchmark.gemini.execution"],
                      m["mailflow_benchmark.gemini.harness"], m["run_gemini_smoke"])
    smoke_path = root / "benchmarks/data/phase4_5_1/smoke_case.json"
    digest = hashlib.sha256(smoke_path.read_bytes()).hexdigest()
    expected = json.loads(smoke_path.read_text(encoding="utf-8"))["cases"][0]["expected_output"]
    usage = {"total_input_tokens": 9000, "total_output_tokens": 800, "total_thought_tokens": 100}
    sent: list[str] = []
    responder = {"fn": lambda r: httpx.Response(200, json={"status": "completed", "usage": usage, "steps": [
        {"type": "model_output", "content": [{"type": "text", "text": json.dumps(expected)}]}]})}
    real_client = httpx.Client

    def fake_client(*a, **k):
        k.pop("transport", None)
        return real_client(transport=httpx.MockTransport(
            lambda r: sent.append(json.loads(r.content)["model"]) or responder["fn"](r)))

    ad.httpx.Client = fake_client  # every adapter client (live or mock) talks to the mock
    cfg = cf.ExperimentConfig(experiment_id="P", model="gemini-3.5-flash-lite", prompt_variant="compact",
                              thinking_level="minimal", max_retries=0, backoff_seconds=0.0)
    flash = cf.ExperimentConfig(experiment_id="Q", model="gemini-3.8-flash", prompt_variant="compact",
                                thinking_level="low", max_retries=0, backoff_seconds=0.0)
    injected = sb.SyntheticRegistry([sb.RegisteredDataset(digest, frozenset({"facts"}), frozenset({"gemini_harness"}))],
                                    "registry:in-memory-probe")
    auth = bu.LiveAuthorization("PROBE", 0.25, "probe", "probe", digest,
                                ("gemini-3.5-flash-lite", "gemini-3.8-flash"), "2099-12-31")
    new_api = "max_attempts" in inspect.signature(ex.authorise_live).parameters
    out = {"root": str(root), "api": "phase-4.5.2" if new_api else "phase-4.5.1"}

    def events(path: Path) -> list[str]:
        return [json.loads(x)["event"] for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def grant_for(dataset, budget):
        return (ex.authorise_live(auth, dataset, [cfg, flash], budget, max_attempts=2) if new_api
                else ex.authorise_live(auth, dataset, [cfg, flash], budget))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # ---- B. injected registry ---------------------------------------------------------------------------
        sent.clear()
        ledger = tmp / "b.jsonl"
        budget = bu.ExperimentBudget("PROBE", 0.25, ledger)
        try:
            dataset = ex.verify_dataset(smoke_path, "facts", injected)
            if not new_api:  # 4.5.1 refused self-declared pending status; give the probe a non-pending copy
                data = json.loads(smoke_path.read_bytes())
                data["review_status"] = "PROBE"
                copy = tmp / "probe_copy.json"
                copy.write_bytes(json.dumps(data).encode("utf-8"))
                d2 = hashlib.sha256(copy.read_bytes()).hexdigest()
                reg2 = sb.SyntheticRegistry([sb.RegisteredDataset(d2, frozenset({"facts"}), frozenset({"gemini_harness"}))],
                                            "registry:in-memory-probe")
                dataset = ex.verify_dataset(copy, "facts", reg2)
                globals_auth = bu.LiveAuthorization("PROBE", 0.25, "probe", "probe", d2, auth.allowed_models, "2099-12-31")
                grant = ex.authorise_live(globals_auth, dataset, [cfg], budget)
            else:
                grant = grant_for(dataset, budget)
            client = ad.GeminiInteractionsClient(live_grant=grant)
            kwargs = {} if new_api else {"budget": budget}
            ha.run_benchmark(cfg, dataset, client, **kwargs)
            out["B_injected_registry"] = {"outcome": "GRANT_OBTAINED_AND_REQUEST_SENT", "requests": len(sent),
                                          "ledger": events(ledger)}
        except Exception as exc:
            out["B_injected_registry"] = {"outcome": f"REFUSED: {type(exc).__name__}", "requests": len(sent),
                                          "ledger": events(ledger)}
        budget.close()

        # ---- A. no-op hook (needs a grant; in 4.5.2 one is only possible after a canonical registration, which
        #         is simulated here exactly as proposed: registry file + REVIEWED_SCOPES) -------------------------
        sent.clear()
        ledger = tmp / "a.jsonl"
        budget = bu.ExperimentBudget("PROBE", 0.25, ledger)

        class NoOpHook:
            def __init__(self, b):
                self.budget = b

            def before(self, attempt):
                pass

            def after(self, attempt, **kw):
                pass

        try:
            if new_api:
                reg = json.loads((root / "benchmarks/synthetic_dataset_registry.json").read_text(encoding="utf-8"))
                reg["datasets"].append({"sha256": digest, "file": "benchmarks/data/phase4_5_1/smoke_case.json",
                                        "dataset_kinds": ["facts"], "entry_points": ["gemini_harness"],
                                        "synthetic_basis": "probe", "registered_on": "probe", "registered_in": "probe",
                                        "review_status": "probe"})
                (tmp / "reg.json").write_text(json.dumps(reg), encoding="utf-8")
                sb.REGISTRY_PATH = tmp / "reg.json"
                sb.REVIEWED_SCOPES = sb.REVIEWED_SCOPES | {(digest, "facts", "gemini_harness")}
                dataset = ex.verify_dataset(smoke_path, "facts", sb.SyntheticRegistry.load(sb.REGISTRY_PATH))
                grant = grant_for(dataset, budget)
            else:
                data = json.loads(smoke_path.read_bytes())
                data["review_status"] = "PROBE"
                copy = tmp / "probe_copy_a.json"
                copy.write_bytes(json.dumps(data).encode("utf-8"))
                d2 = hashlib.sha256(copy.read_bytes()).hexdigest()
                reg2 = sb.SyntheticRegistry([sb.RegisteredDataset(d2, frozenset({"facts"}), frozenset({"gemini_harness"}))],
                                            "registry:in-memory-probe")
                dataset = ex.verify_dataset(copy, "facts", reg2)
                grant = ex.authorise_live(bu.LiveAuthorization("PROBE", 0.25, "p", "p", d2, auth.allowed_models,
                                                               "2099-12-31"), dataset, [cfg], budget)
            client = ad.GeminiInteractionsClient(live_grant=grant)
            client.call(request_id="probe", model="gemini-3.5-flash-lite", system="S", user="U", schema={},
                        thinking_level="minimal", max_output_tokens=4096, timeout_seconds=5, max_retries=0,
                        backoff_seconds=0, budget_hook=NoOpHook(budget))
            out["A_noop_hook"] = {"outcome": "REQUEST_SENT_WITHOUT_RESERVATION", "requests": len(sent),
                                  "ledger": events(ledger)}
        except Exception as exc:
            out["A_noop_hook"] = {"outcome": f"REFUSED: {type(exc).__name__}", "requests": len(sent),
                                  "ledger": events(ledger)}
        budget.close()

        # ---- C. smoke continues after a failed first request (offline mock clients) --------------------------
        for name, fn in (("invalid_json", lambda r: httpx.Response(200, json={"status": "completed", "usage": usage,
                          "steps": [{"type": "model_output", "content": [{"type": "text", "text": "{bad"}]}]})),
                         ("missing_usage", lambda r: httpx.Response(200, json={"status": "completed", "steps": [
                             {"type": "model_output", "content": [{"type": "text", "text": json.dumps(expected)}]}]}))):
            sent.clear()
            responder["fn"] = fn
            _, configs = sm.load_plan()
            fixture = sb.SyntheticRegistry.for_test_fixture(smoke_path, "facts", entry_points={"gemini_harness"})
            dataset = ex.verify_dataset(smoke_path, "facts", fixture)
            budget = bu.ExperimentBudget("S", 0.25, tmp / f"c_{name}.jsonl")
            mock = httpx.MockTransport(lambda r: None)  # replaced by fake_client
            if new_api:
                client = ad.GeminiInteractionsClient(transport=mock, budget=budget)
                report = sm.run_smoke(client, dataset, configs)
            else:
                client = ad.GeminiInteractionsClient(transport=mock)
                report = sm.run_smoke(client, dataset, budget, configs)
            out[f"C_smoke_after_{name}"] = {"requests": len(sent), "models": list(sent), "stopped": report["stopped"]}
            budget.close()
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
