from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODELS = (
    "qwen2.5:7b", "qwen2.5:14b", "mistral-nemo:latest",
    "llama3.1:8b", "mistral:7b",
)


@dataclass(frozen=True)
class Settings:
    endpoint: str = os.getenv("MAILFLOW_OLLAMA_URL", "http://127.0.0.1:11435")
    context_size: int = 4096
    output_tokens: int = 512
    temperature: float = 0.0
    seed: int = 42
    keep_alive: str = "30s"
    timeout_seconds: float = 120.0
    retries: int = 1
    repeats: int = 1
    models: tuple[str, ...] = DEFAULT_MODELS
    dataset: Path = ROOT / "benchmarks" / "data" / "synthetic_emails.json"
    output_dir: Path = ROOT / "benchmarks" / "reports"

    def __post_init__(self) -> None:
        if self.context_size < 1024 or self.output_tokens < 128 or self.output_tokens >= self.context_size:
            raise ValueError("Invalid context/output token budget")
        if self.repeats < 1 or self.retries < 0 or self.timeout_seconds <= 0:
            raise ValueError("Invalid repeats, retries or timeout")
        if not self.endpoint.startswith(("http://127.0.0.1:", "http://localhost:")):
            raise ValueError("Endpoint must use a local SSH tunnel")
