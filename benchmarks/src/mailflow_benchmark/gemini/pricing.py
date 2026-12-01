"""Gemini model catalogue and Standard-tier prices as read on 2026-12-01 (Gemini Developer API).

Every figure comes from Google's public pages listed in SOURCES and must be re-verified before any
cost decision or live run: prices and model lifecycles change (two Flash price changes are already
announced). Prices are USD per 1M tokens. Thinking tokens are billed as output tokens.
Vertex AI prices could not be retrieved on 2026-12-01 and are NOT represented here.
"""
from __future__ import annotations

from dataclasses import dataclass

VERIFIED_ON = "2026-12-01"
SOURCES = {
    "models": "https://aistudio.google.com/docs/models (redirected from ai.google.dev/gemini-api/docs/models)",
    "pricing": "https://aistudio.google.com/docs/pricing (redirected from ai.google.dev/gemini-api/docs/pricing)",
    "deprecations": "https://aistudio.google.com/docs/deprecations",
    "thinking": "https://aistudio.google.com/docs/thinking",
    "caching": "https://aistudio.google.com/docs/caching",
}


@dataclass(frozen=True)
class PricePeriod:
    start: str | None  # inclusive ISO date, None = open
    end: str | None    # inclusive ISO date, None = open
    input: float
    output: float      # includes thinking tokens
    cached_input: float
    cache_storage_per_hour: float


@dataclass(frozen=True)
class ModelInfo:
    model_id: str
    family: str             # "flash-lite" | "flash"
    lifecycle: str          # "stable" as read on VERIFIED_ON
    shutdown: str | None    # announced shutdown date, None = none announced
    thinking_levels: tuple[str, ...]
    default_thinking: str
    prices: tuple[PricePeriod, ...]


_FLASH_PRICES = (
    PricePeriod(None, "2026-12-31", 0.75, 3.75, 0.075, 0.50),
    PricePeriod("2027-01-01", None, 1.50, 7.50, 0.15, 1.00),
)
MODELS = {
    "gemini-3.5-flash-lite": ModelInfo("gemini-3.5-flash-lite", "flash-lite", "stable", None,
                                       ("minimal", "low", "medium", "high"), "minimal",
                                       (PricePeriod(None, None, 0.30, 2.50, 0.03, 1.00),)),
    "gemini-3.1-flash-lite": ModelInfo("gemini-3.1-flash-lite", "flash-lite", "stable", "2027-05-07",
                                       ("minimal", "low", "medium", "high"), "minimal",
                                       (PricePeriod(None, None, 0.25, 1.50, 0.025, 1.00),)),
    "gemini-3.8-flash": ModelInfo("gemini-3.8-flash", "flash", "stable", None,
                                  ("low", "medium", "high"), "medium", _FLASH_PRICES),
    "gemini-3.6-flash": ModelInfo("gemini-3.6-flash", "flash", "stable", None,
                                  ("minimal", "low", "medium", "high"), "medium", _FLASH_PRICES),
}
# Implicit caching: documented minimum 4,096 input tokens for Gemini 3 models (not listed explicitly for
# gemini-3.5-flash-lite); best-effort, entries may be evicted; no storage fee for implicit caching.
IMPLICIT_CACHE_MIN_TOKENS = 4096


def price_on(model_id: str, on_date: str) -> PricePeriod:
    info = MODELS[model_id]
    for period in info.prices:
        if (period.start is None or period.start <= on_date) and (period.end is None or on_date <= period.end):
            return period
    raise ValueError(f"No price period for {model_id} on {on_date}")


def call_cost_usd(model_id: str, on_date: str, *, input_tokens: int, output_tokens: int,
                  thought_tokens: int = 0, cached_tokens: int = 0) -> float:
    """Cost of one call. Assumption: cached tokens are a subset of input tokens (usage reports both)."""
    p = price_on(model_id, on_date)
    uncached = max(input_tokens - cached_tokens, 0)
    return (uncached * p.input + cached_tokens * p.cached_input + (output_tokens + thought_tokens) * p.output) / 1e6
