"""Deterministic offline provider for fictional fixtures. It never touches the network.

Each fixture message has an entry in ``mock_answers.json``:
  {"mode": "answer", "output": {...12 fields...}}
  {"mode": "invalid", "output": {...}}           -> returned as-is; the V1 validator rejects it
  {"mode": "error", "code": "..."}               -> permanent provider failure (after bounded retries)
  {"mode": "transient", "fail_times": N, "output": {...}} -> fails N attempts, then answers
A message without an entry raises ``MOCK_NO_ANSWER`` (the email stays visible and goes to review).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .provider import ProviderError


class MockProvider:
    name = "mock"

    def __init__(self, answers: dict[str, dict[str, Any]]):
        self._answers = answers

    @classmethod
    def from_file(cls, path: Path) -> MockProvider:
        return cls(json.loads(Path(path).read_text(encoding="utf-8"))["answers"])

    def classify(self, email: dict[str, Any], *, attempt: int) -> Any:
        entry = self._answers.get(str(email.get("message_ref")))
        if entry is None:
            raise ProviderError("MOCK_NO_ANSWER", transient=False)
        mode = entry.get("mode")
        if mode == "error":
            raise ProviderError(entry.get("code", "MOCK_PROVIDER_ERROR"), transient=True)
        if mode == "transient" and attempt <= int(entry.get("fail_times", 1)):
            raise ProviderError("MOCK_TRANSIENT_ERROR", transient=True)
        if mode in ("answer", "invalid", "transient"):
            return copy.deepcopy(entry["output"])
        raise ProviderError("MOCK_BAD_ENTRY", transient=False)
