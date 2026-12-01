"""Reproducible experiment configuration for the Gemini benchmark harness."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .pricing import MODELS

# "synthetic_compat": synthetic-only payload for the one-request free-tier compatibility test
# (benchmarks/prompts/compat_synthetic; no knowledge-base content, neutral ids).
# "compact_sanitized": compact prompt with pending-confidentiality terms replaced (Stage 2 EVAL2 benchmark,
# benchmarks/prompts/eval2_sanitized).
# "compact_v1": MailFlow V1 12-field classification prompt (benchmarks/prompts/v1_sanitized).
VARIANTS = ("minimal", "compact", "complete", "synthetic_compat", "compact_sanitized", "compact_v1")
ESCALATION_TRIGGERS = frozenset({"invalid_output", "contract_violation", "uncertain_category", "ambiguous_request",
                                 "missing_context", "action_unknown"})


@dataclass(frozen=True)
class ExperimentConfig:
    experiment_id: str
    model: str
    prompt_variant: str
    thinking_level: str
    max_output_tokens: int = 4096
    timeout_seconds: float = 60.0
    max_retries: int = 2
    backoff_seconds: float = 2.0
    repeats: int = 1
    escalation_model: str | None = None
    escalation_thinking_level: str | None = None
    escalation_triggers: tuple[str, ...] = field(default_factory=tuple)
    # Spending is NOT a configuration field (Phase 4.5.1): one ExperimentBudget, created from a written
    # LiveAuthorization, is shared by every configuration, retry and escalation (gemini/budget.py).
    price_date: str = "2027-01-01"      # prices applied for cost ESTIMATES (Flash prices change on that date)

    def __post_init__(self):
        if self.model not in MODELS:
            raise ValueError("Unknown or unverified model id")
        if self.prompt_variant not in VARIANTS:
            raise ValueError("Unknown prompt variant")
        if self.thinking_level not in MODELS[self.model].thinking_levels:
            raise ValueError("Thinking level not documented for this model")
        if not (0 <= self.max_retries <= 3 and 1 <= self.repeats <= 3 and 0 < self.timeout_seconds <= 300):
            raise ValueError("Retries, repeats or timeout outside the bounded range")
        if not (isinstance(self.max_output_tokens, int) and 0 < self.max_output_tokens <= 65_536):
            raise ValueError("max_output_tokens must be a positive bounded integer")
        if self.escalation_model is not None:
            if self.escalation_model not in MODELS or self.escalation_model == self.model:
                raise ValueError("Escalation model must be a different known model")
            if self.escalation_thinking_level not in MODELS[self.escalation_model].thinking_levels:
                raise ValueError("Escalation thinking level not documented for that model")
            if not self.escalation_triggers or not set(self.escalation_triggers) <= ESCALATION_TRIGGERS:
                raise ValueError("Escalation needs known triggers")
        elif self.escalation_triggers:
            raise ValueError("Triggers given without an escalation model")

    def to_dict(self) -> dict:
        data = asdict(self)
        data["escalation_triggers"] = list(self.escalation_triggers)
        return data

    def config_hash(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True).encode("utf-8")).hexdigest()

    @classmethod
    def from_file(cls, path: Path) -> list["ExperimentConfig"]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        configs = data["configs"]
        if not isinstance(configs, list) or not configs:
            raise ValueError("Experiment file has no configurations")
        return [cls(**{**c, "escalation_triggers": tuple(c.get("escalation_triggers", ()))}) for c in configs]
