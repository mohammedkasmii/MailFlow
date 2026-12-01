"""Package explicit Phase 3.1 benchmark artifacts without private source material."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESTINATION = ROOT / "MailFlow-Phase3.1-Review.zip"
REPORTS = ROOT / "benchmarks" / "reports" / "phase3_1"


def selected_files() -> list[Path]:
    files = [
        ROOT / "benchmarks" / "pyproject.toml",
        ROOT / "benchmarks" / "candidate_rules.json",
        ROOT / "benchmarks" / "candidate_category_guidance_phase31.txt",
        ROOT / "benchmarks" / "data" / "development_challenge.json",
        ROOT / "benchmarks" / "data" / "phase31_synthetic.json",
        ROOT / "benchmarks" / "tools" / "phase31_offline.py",
        ROOT / "benchmarks" / "tools" / "phase31_artifacts.py",
        ROOT / "benchmarks" / "tools" / "package_phase31.py",
        *sorted((ROOT / "benchmarks" / "src" / "mailflow_benchmark").glob("*.py")),
        *sorted((ROOT / "benchmarks" / "tests").glob("*.py")),
        *sorted(path for path in REPORTS.rglob("*") if path.is_file()),
    ]
    if not all(path.is_file() for path in files):
        raise ValueError("Expected package file is missing")
    return sorted(set(files))


def package() -> tuple[Path, int]:
    if DESTINATION.exists():
        raise FileExistsError("Review archive already exists; refusing to overwrite")
    files = selected_files()
    forbidden = (
        "research/", "knowledge-base/", "docs/", "evaluation/", ".venv/", "venv/",
        "__pycache__/", "phase3/a-", "phase3/b-", "phase3/c-", "synthetic_emails.json",
        "mailflow-phase3-review.zip",
    )
    names = [str(path.relative_to(ROOT)).replace("\\", "/") for path in files]
    if any(any(token in name.lower() for token in forbidden) for name in names):
        raise ValueError("Forbidden path selected for archive")
    for path, name in zip(files, names):
        if path.suffix.lower() in (".json", ".jsonl", ".md", ".py", ".txt", ".csv", ".toml"):
            text = path.read_text(encoding="utf-8")
            addresses = re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
            if any(not address.endswith(".invalid") for address in addresses):
                raise ValueError(f"Non-synthetic email address in {name}")
    with zipfile.ZipFile(DESTINATION, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, name in zip(files, names):
            archive.write(path, name)
    with zipfile.ZipFile(DESTINATION) as archive:
        if archive.testzip() is not None or sorted(archive.namelist()) != sorted(names):
            raise ValueError("Archive integrity or file list mismatch")
    return DESTINATION, len(names)


if __name__ == "__main__":
    path, count = package()
    print(path, "files", count, "bytes", path.stat().st_size)
