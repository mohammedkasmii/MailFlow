from __future__ import annotations

from typing import Any, Protocol


class ProviderError(Exception):
    """A provider call failed. ``code`` is a stable, content-free code; ``transient`` allows a bounded retry."""

    def __init__(self, code: str, *, transient: bool = True):
        super().__init__(code)
        self.code = code
        self.transient = transient


class ClassificationProvider(Protocol):
    name: str

    def classify(self, email: dict[str, Any], *, attempt: int) -> Any:
        """Return the raw 12-field V1 provider output (canonical IDs). Must not perform network calls in M1."""
        ...
