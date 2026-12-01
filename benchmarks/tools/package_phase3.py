"""Package synthetic Phase 3 review evidence from an explicit local allowlist."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "MailFlow-Phase3-Review.zip"


def selected_files() -> list[Path]:
    items: list[Path] = []
    for name in ("README.md", "pyproject.toml", "candidate_rules.json"):
        items.append(ROOT / "benchmarks" / name)
    for folder, allowed in (
        (ROOT / "benchmarks" / "src", {".py"}),
        (ROOT / "benchmarks" / "tests", {".py"}),
        (ROOT / "benchmarks" / "tools", {".py"}),
        (ROOT / "benchmarks" / "data", {".json"}),
        (ROOT / "benchmarks" / "reports", {".json", ".jsonl", ".csv", ".md"}),
        (ROOT / "knowledge-base", {".json"}),
    ):
        items.extend(path for path in folder.rglob("*") if path.is_file()
                     and path.suffix in allowed
                     and not any(part in {".venv", "__pycache__", ".git", ".pytest_cache"} for part in path.parts))
    for name in ("PRD.md", "BUSINESS_CONTEXT.md", "DECISION_LOG.md"):
        items.append(ROOT / "docs" / name)
    result = sorted(set(items), key=lambda path: path.relative_to(ROOT).as_posix())
    for path in result:
        if not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError(f"Unsafe or missing review file: {path}")
    return result


def main() -> None:
    if TARGET.exists():
        raise FileExistsError(f"Archive already exists: {TARGET}")
    files = selected_files()
    required = {
        "benchmarks/reports/phase3/PHASE3_REPORT.md",
        "benchmarks/reports/phase3/P1_FAILURE_ANALYSIS.md",
        "benchmarks/reports/phase3/GUARDRAIL_ANALYSIS.md",
        "benchmarks/reports/phase3/DATASET_QUALITY_REPORT.md",
        "benchmarks/reports/phase3/original_development_only.json",
        "benchmarks/reports/phase3/A-original/prompts.jsonl",
        "benchmarks/reports/phase3/B-challenge/prompts.jsonl",
        "benchmarks/reports/phase3/A-original/run.json",
        "benchmarks/reports/phase3/B-challenge/run.json",
        "benchmarks/reports/phase3/C-original/run.json",
        "benchmarks/data/development_challenge.json",
    }
    names = {path.relative_to(ROOT).as_posix() for path in files}
    missing = required - names
    if missing:
        raise ValueError(f"Required Phase 3 evidence missing: {sorted(missing)}")
    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(),
                "scope": "Synthetic Phase 3 development review; no frozen test inference",
                "files": {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in files}}
    with ZipFile(TARGET, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"{TARGET} ({len(files)} files; {TARGET.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
