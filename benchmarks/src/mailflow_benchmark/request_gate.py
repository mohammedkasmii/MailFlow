"""Single pre-inference gate shared by the runner and the payload export (Phase 4.2.1).

``gate_request`` is the only path from an email to model-request text in candidate mode:
screen -> build prompt from the sanitized email -> verify the exact user text that will be
serialized -> verify the system text does not depend on the email. Any failure holds the
message (route ``review``) with content-free diagnostics; nothing is rerouted elsewhere.
Pattern-based: it reduces known leak paths, it does not guarantee that every secret is found.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from .catalog import Catalog
from .security_candidate import (
    BLOCKING_RULES, FIELDS, SecurityScreen, scan_outbound_text, screen_authentication,
)
from .variants import prompt_for


@dataclass(frozen=True)
class GatedRequest:
    screen: SecurityScreen
    system: str | None = None
    user: str | None = None

    @property
    def allowed(self) -> bool:
        return self.screen.route in ("pass", "redact") and self.user is not None


@lru_cache(maxsize=16)
def _static_system(variant: str, transport: str) -> str | None:
    system, _ = prompt_for(Catalog(), {name: "" for name in FIELDS}, variant, transport)
    return system


def malformed_fields(email) -> tuple[str, ...]:
    """Content-free description of fields whose value is not a string (or the whole message)."""
    if not isinstance(email, dict):
        return (f"message_type:{type(email).__name__}",)
    return tuple(f"{name}:{type(value).__name__}" for name, value in email.items()
                 if value is not None and not isinstance(value, str))


def gate_request(catalog: Catalog, email, variant: str, transport: str) -> GatedRequest:
    screen = screen_authentication(email)
    if screen.route not in ("pass", "redact"):
        return GatedRequest(screen)
    try:
        system, user = prompt_for(catalog, screen.email, variant, transport)
    except Exception as exc:  # noqa: BLE001 - fail closed without echoing content
        return GatedRequest(_held(screen, "prompt_build_failed", (f"exception:{type(exc).__name__}",)))
    findings = scan_outbound_text(user)
    if system != _static_system(variant, transport):
        findings.append("system_prompt_depends_on_email")
    # The sanitized email still carries authentication wording (so a re-screen may say
    # "review"); what must not happen is a new redaction or a blocking rule.
    second = screen_authentication(screen.email)
    if second.redaction_count or BLOCKING_RULES & set(second.matched_rules):
        findings.append("rescreen_not_clean")
    if findings:
        return GatedRequest(_held(screen, "outbound_verification_failed", tuple(findings)))
    return GatedRequest(screen, system, user)


def _held(screen: SecurityScreen, rule: str, diagnostics: tuple[str, ...]) -> SecurityScreen:
    return replace(screen, route="review", matched_rules=tuple(dict.fromkeys((*screen.matched_rules, rule))),
                   reason="Outbound request failed verification; no inference is allowed.",
                   diagnostics=tuple(dict.fromkeys((*screen.diagnostics, *diagnostics))))
