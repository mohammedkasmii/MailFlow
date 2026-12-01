"""Re-export historical runs with the current code and compare with the stored prompts.jsonl.

Usage (from the repository root):
    python -X utf8 benchmarks/tools/verify_historical_exports.py

Offline: reads run.json, the matching dataset (found by SHA-256) and the stored export; writes
only to a temporary directory. Reports, per run, whether every stored record is reproduced
byte-for-byte, and which records the current security gate now withholds (content-free).
Historical files are never modified.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mailflow_benchmark.payload_export import export_payloads  # noqa: E402


def main() -> int:
    datasets = {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in (ROOT / "data").rglob("*.json")}
    summary, failed = {}, False
    for stored in sorted((ROOT / "reports").rglob("prompts.jsonl")):
        run_dir = stored.parent
        name = str(run_dir.relative_to(ROOT)).replace("\\", "/")
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        dataset = datasets.get(run["dataset_hash"])
        if dataset is None:
            summary[name] = {"status": "dataset_not_found"}
            failed = True
            continue
        with tempfile.TemporaryDirectory() as tmp:
            try:
                export_payloads(run, dataset, Path(tmp))
            except ValueError as exc:
                summary[name] = {"status": "export_refused", "reason": str(exc)}
                failed = True
                continue
            new = (Path(tmp) / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
        old = stored.read_text(encoding="utf-8").splitlines()
        old_records = [json.loads(x) for x in old]
        new_records = [json.loads(x) for x in new]
        withheld = [f"{r.get('model')}|{r.get('case_id')}" for r in new_records
                    if r.get("reason") == "withheld_by_security_gate"]
        identical = sum(a == b for a, b in zip(old, new))

        def label_only(a, b):
            # Pre-existing drift: a bypassed record whose free-text reason label was renamed by an
            # earlier exporter (for example "synthetic OTP screen" -> "security_bypass"). Neither
            # side carries prompt content.
            return (a.get("inference_bypassed") is True and b.get("inference_bypassed") is True
                    and {k: v for k, v in a.items() if k != "reason"} == {k: v for k, v in b.items() if k != "reason"})

        label_drift = [f"{a.get('model')}|{a.get('case_id')}" for a, b in zip(old_records, new_records)
                       if a != b and label_only(a, b)]
        differing = [f"{a.get('model')}|{a.get('case_id')}" for a, b in zip(old_records, new_records)
                     if a != b and not label_only(a, b) and b.get("reason") != "withheld_by_security_gate"]
        if len(old) != len(new):
            differing.append(f"record_count {len(old)} -> {len(new)}")
        status = ("identical" if old == new else "changed" if differing
                  else "content_identical_preexisting_label_drift" if not withheld else "withheld_or_label_only")
        failed |= status == "changed"
        summary[name] = {"status": status, "records": len(old), "identical_records": identical,
                         "withheld_by_current_gate": withheld, "preexisting_label_drift": label_drift,
                         "other_differences": differing}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
