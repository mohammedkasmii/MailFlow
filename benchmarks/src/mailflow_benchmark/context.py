"""Context accounting without pretending to have model-specific tokenizers."""
from __future__ import annotations

import re


def preflight(system: str | None, user: str, context_size: int, output_tokens: int) -> dict:
    text = (system or "") + user
    byte_upper_bound = len(text.encode("utf-8"))
    # Heuristic is diagnostic only. A byte bound is proof of fit when it passes;
    # otherwise the request proceeds with explicit uncertainty and postflight.
    rough = len(re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)) * 2
    available = context_size - output_tokens
    return {"utf8_byte_upper_bound": byte_upper_bound, "rough_token_estimate": rough,
            "available_prompt_tokens": available,
            "status": "proven_fit" if byte_upper_bound <= available else "uncertain"}


def postflight(prompt_tokens: int | None, context_size: int, output_tokens: int) -> str:
    if prompt_tokens is None:
        return "uncertain_no_prompt_count"
    if prompt_tokens + output_tokens > context_size:
        return "context_overflow"
    if prompt_tokens + output_tokens >= context_size * .95:
        return "near_context_limit"
    return "fits_observed"
