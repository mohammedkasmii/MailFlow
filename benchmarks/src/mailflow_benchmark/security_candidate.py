"""Candidate pre-inference authentication screening for synthetic development mail.

Phase 4.2.1 policy (fail-closed, pattern-based; it cannot detect every possible secret):

1. Boundary: the input must be a mapping whose screened fields are ``str`` or ``None``.
   Anything else is held for review with content-free diagnostics; the screen never raises.
2. Canonicalization: every field is HTML-unescaped until stable and NFKC-normalized before
   detection. The sanitized output is built from the canonical text, so the text that was
   screened is exactly the text that may be sent.
3. Explicit credential indicators (``api_key``, ``password``, ``token``, ``Authorization:``,
   authentication-code wording followed by a separator, ...) redact the following value
   regardless of its length.
4. Suspicious formats (bidirectional controls, zero-width characters inside a token, runs of
   numeric character references, nested encoding, unterminated key blocks) are held.
5. Long opaque encoded strings are never silently removed: a run directly labelled as a
   business reference is preserved; any other run is held for human review, unchanged.
6. After redaction, a residual scan must find nothing, otherwise the message is held.
"""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field as dataclass_field

FIELDS = ("sender", "subject", "body", "quoted_history", "attachment_name")
AUTH = re.compile(
    r"\b(?:otp|mfa|2fa|one.time (?:code|password|passcode)|"
    r"codes? (?:de |d['’])?(?:connexion|authentification|vérification|verification|sécurité|securite|secours|validation)|"
    r"mots? de passe (?:à usage unique|a usage unique|temporaires?)|"
    r"(?:backup|recovery) code|"
    r"(?:authentication|verification|security|login|sign.in) code|"
    r"(?:réinitialis(?:ation|er)|reinitialis(?:ation|er)|reset)"
    r" (?:du |votre |your |the )?(?:mot de passe|password)|"
    r"password reset|reset password|authentication token|jeton d['’]authentification)\b",
    re.I,
)
# An authentication cue directly followed by a separator names its value explicitly: the value
# is redacted whatever its length. After "est"/"is" the value must contain a digit.
AUTH_VALUE = re.compile(
    r"(?:" + AUTH.pattern + r")\s*(?:[:=]\s*(?P<v1>[^\s,;]+?)|\s(?:est|is)\s*:?\s*(?P<v2>(?=[^\s,;]*\d)[^\s,;]+?))"
    r"(?=[\s,;]|[.!?](?:\s|$)|$)",
    re.I,
)
# Digits split by spaces, dots or dashes (``4 8 2 9 1 3``): only checked in authentication context.
SPACED_DIGITS = re.compile(r"(?<![\w.])\d{1,3}(?:[  .\-]\d{1,3}){2,}(?![\w])")
CODE = re.compile(r"\[(?:CODE_FICTIF|OTP_EXEMPLE|CODE_TEST)\]|\b(?:\d{4,8}|[A-Za-z0-9]{6,12})\b", re.I)
URL = re.compile(r"https?://[^\s<>'\"]+", re.I)
# Value after an explicit indicator: a double-quoted string (spaces allowed, one line) or a bare run.
_VALUE = r"(?:\"(?!\[AUTH_REDACTED\])([^\"\n]+)\"|[\"']?(?!\[AUTH_REDACTED\])([^\s,;&\"'<>]+))"
TOKEN = re.compile(r"\b(?:[A-Za-z]+_)?(?:token|jeton)[\"']?\s*(?:[:=]|=>)\s*" + _VALUE, re.I)
_CREDENTIAL_KEY = (
    r"(?:x-)?api[_\- ]?key|apikey|access[_\- ]?key|private[_\- ]?key|client[_\- ]?secret|secret|"
    r"password|passwd|passcode|pwd|pin|mot de passe|mdp|"
    r"cl[ée] (?:api|secr[èe]te|priv[ée]e|d['’]acc[èe]s)"
)
CREDENTIAL_KV = re.compile(r"\b(?:" + _CREDENTIAL_KEY + r")[\"']?\s*(?:[:=]|=>)\s*" + _VALUE, re.I)
CREDENTIAL_IS = re.compile(
    r"\b(?:" + _CREDENTIAL_KEY + r")\s+(?:est|is)\s*:?\s*[\"']?(?!\[AUTH_REDACTED\])((?=[^\s,;]*\d)[^\s,;&\"'<>]+)",
    re.I,
)
# A wrapped continuation line is redacted only if it looks token-like (contains a digit or ._~+/-).
_WRAP = r"(?:\r?\n(?=[^\s]*[\d._~+/\-])[A-Za-z0-9._~+/\-]{6,}={0,2})*"
AUTHORIZATION = re.compile(
    r"\bAuthorization\s*[:=]\s*(?:(?:Bearer|Basic|Token|Digest|ApiKey|Key|Negotiate|NTLM)\s+)?+"
    r"(?!\[AUTH_REDACTED\])([^\s,;]+" + _WRAP + ")",
    re.I,
)
BEARER = re.compile(
    r"\bBearer\s+(?!\[AUTH_REDACTED\])((?=[^\s]*[\d._~+/=\-])[A-Za-z0-9._~+/\-]+={0,2}" + _WRAP + ")", re.I
)
BEARER_AMBIGUOUS = re.compile(r"\bBearer\s+(?!\[AUTH_REDACTED\])[A-Za-z]", re.I)
BASIC_PADDED = re.compile(r"\bBasic\s+([A-Za-z0-9+/]+={1,2})(?![A-Za-z0-9+/=])", re.I)
JWT = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
PEM = re.compile(r"-----BEGIN [A-Z0-9 ]+-----.*?-----END [A-Z0-9 ]+-----", re.S)
PEM_OPEN = re.compile(r"-----BEGIN [A-Z0-9 ]+-----")
SENSITIVE_URL_PARAM = re.compile(
    r"[?&](?:access_token|id_token|refresh_token|token|reset_token|otp|code|api_key|apikey|api-key|key|"
    r"client_secret|secret|password|pwd|sig|signature|auth)=",
    re.I,
)
# Long unbroken base64-alphabet run with mixed case and digits. "_" and "-" are separators here,
# so ordinary joined words ("Rapport_expertise_2026-11-30_D700229") are not one opaque run.
OPAQUE_BLOB = re.compile(
    r"(?<![A-Za-z0-9+/=])(?=[A-Za-z0-9+/]*\d)(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[A-Z])"
    r"[A-Za-z0-9+/]{32,}={0,2}(?![A-Za-z0-9+/=])"
)
# Business-reference label directly before an opaque run (same line, nothing in between but
# punctuation): the run is treated as a business identifier and preserved.
BUSINESS_REF_LABEL = re.compile(
    r"(?:r[ée]f(?:[ée]rence)?|dossier|sinistre|police|contrat|claim|policy|reference|"
    r"n°|num[ée]ro|no\.)\s*(?:dossier|sinistre|n°|no\.?|#)?\s*[:#.]?\s*$",
    re.I,
)
# Suspicious formats routed to manual review rather than guessed at.
BIDI_CONTROL = re.compile(r"[‪-‮⁦-⁩]")
OBFUSCATED_RUN = re.compile(r"[A-Za-z0-9][​-‍⁠­]+[A-Za-z0-9]")
ENCODED_ENTITIES = re.compile(r"(?:&#x?[0-9a-f]+;){4,}", re.I)
BUSINESS = re.compile(
    r"\b(?:devis|sinistre|facture|rapport|expertise|garage|quittance|garantie|"
    r"réparation|reparation|claim|invoice|estimate|vehicle|dossier|publication)\b",
    re.I,
)
NOTIFICATION = re.compile(
    r"\b(?:votre|your|use|utilisez|valable|expires?|expire|ne partagez|do not share|"
    r"connexion|sign.in|verification|vérification|authentification)\b",
    re.I,
)
APPOINTMENT = re.compile(
    r"\b(?:rendez[- ]vous|rdv|appointment|meeting|réunion|reunion|"
    r"réservation|reservation|booking|livraison|delivery)\b",
    re.I,
)
REQUEST = re.compile(
    r"\b(?:merci de|veuillez|pouvez[- ]vous|pourriez[- ]vous|"
    r"please|could you|can you|confirmer|confirm|planifier|schedule)\b",
    re.I,
)
AUTH_ONLY_SUBJECT = re.compile(
    r"\s*(?:connexion|code (?:de |d['’])?(?:connexion|vérification|verification|authentification)|"
    r"(?:security|mfa|otp) notification|password reset|reset password|"
    r"réinitialisation (?:du |de votre )?mot de passe|vérification|verification)"
    r"(?:\s*\[AUTH_REDACTED\])?\s*[.!?]?\s*",
    re.I,
)
AUTH_ONLY_BODY = re.compile(
    r"\s*(?:"
    r"(?:votre|your)\s+(?:code (?:de |d['’])?(?:connexion|vérification|verification|authentification)|"
    r"(?:mfa|otp|verification|authentication) code)\s*(?:est|is|:|=)\s*\[AUTH_REDACTED\]"
    r"|code (?:de |d['’])?(?:connexion|vérification|verification)\s*[:=]?\s*\[AUTH_REDACTED\]"
    r"|reset your password at\s*\[AUTH_REDACTED\]"
    r")\s*\.?\s*(?:ne (?:le partagez pas|partagez pas (?:ce code|le code))|"
    r"do not share (?:it|this code))?"
    r"\s*\.?\s*",
    re.I | re.S,
)
CLAIM = re.compile(r"D\d{6}\b", re.I)
REGISTRATION = re.compile(r"\d{3,6}[- ]?[A-Z][- ]?\d{1,3}\b", re.I)
REDACTED = "[AUTH_REDACTED]"
_MAX_UNESCAPE_ROUNDS = 4
# Rules that always mean "do not send", whatever the route of a second screening pass.
BLOCKING_RULES = frozenset({
    "malformed_message", "unsupported_field_type", "screen_internal_error",
    "suspicious_control_characters", "obfuscated_token", "encoded_entities", "nested_encoding",
    "invalid_escape_sequence", "unsupported_escape_sequence", "control_characters",
    "unterminated_key_block", "incomplete_sanitization", "opaque_content_unverified",
})
_EMPTY = {name: "" for name in FIELDS}


def bypass_prediction() -> dict:
    return {
        "primary_category_id": "CAT_AUTO_SYSTEME",
        "category_ids": ["CAT_AUTO_SYSTEME"],
        "priority": "P4",
        "business_action_required": False,
        "requires_review": False,
        "reason_fr": "Notification d'authentification reconnue sans inférence.",
        "intent_ids": None,
        "flags": None,
        "evidence": None,
        "extracted_references": None,
        "field_availability": {
            "intent_ids": "unavailable", "flags": "unavailable",
            "evidence": "unavailable", "extracted_references": "unavailable",
        },
    }


@dataclass(frozen=True)
class SecurityScreen:
    route: str
    email: dict[str, str]
    matched_rules: tuple[str, ...]
    reason: str
    redaction_count: int = 0
    # Content-free diagnostics (field names, type names, rule names only).
    diagnostics: tuple[str, ...] = dataclass_field(default=())


INVISIBLE = re.compile(r"[​-‍⁠﻿­]")


# Phase 4.2.2: literal escape sequences typed into the text (``api\u005fkey``) are decoded like
# HTML references, because a model may read them as the characters they name. Any number of
# leading backslashes is consumed (``\\u005f``); nesting with HTML (``&#92;u005f``) or with an
# escaped backslash (``\u005cu005f``) unwinds over successive rounds, bounded by
# _MAX_UNESCAPE_ROUNDS. Forms that are not decoded are held, not guessed at.
LITERAL_ESCAPE = re.compile(r"\\+(?:u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|x([0-9a-fA-F]{2}))")
# C0 controls except tab (09), line feed (0A) and carriage return (0D); DEL; C1 controls.
CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
UNSUPPORTED_ESCAPE = re.compile(r"\\(?:N\{[^}\n]{1,60}\}|u\{[0-9a-fA-F]{1,6}\}|[0-7]{3})")


def _decode_literal_escapes(value: str) -> tuple[str, bool]:
    """Return (decoded text, invalid). Surrogates and out-of-range code points are invalid."""
    invalid = False

    def replace_escape(match: re.Match) -> str:
        nonlocal invalid
        code = int(next(group for group in match.groups() if group is not None), 16)
        if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
            invalid = True
            return match.group()
        return chr(code)

    return LITERAL_ESCAPE.sub(replace_escape, value), invalid


def decode_text(value: str) -> tuple[str, bool, bool]:
    """Return (decoded text, stable, invalid_escape) before NFKC and invisible-character removal."""
    current, invalid = value, False
    for _ in range(_MAX_UNESCAPE_ROUNDS):
        decoded, bad = _decode_literal_escapes(html.unescape(current))
        invalid |= bad
        if decoded == current:
            return current, True, invalid
        current = decoded
    decoded, bad = _decode_literal_escapes(html.unescape(current))
    return current, decoded == current, invalid or bad


def canonicalize(value: str) -> tuple[str, bool]:
    """Return (canonical text, stable).

    HTML references and literal escape sequences are decoded until stable (at most
    _MAX_UNESCAPE_ROUNDS rounds), then NFKC, then invisible characters (zero-width, word joiner,
    BOM, soft hyphen) are removed. Invisible characters inside a token are also held separately
    as ``obfuscated_token``.
    """
    decoded, stable, _ = decode_text(value)
    return INVISIBLE.sub("", unicodedata.normalize("NFKC", decoded)), stable


def _is_code_candidate(candidate: str) -> bool:
    if CLAIM.fullmatch(candidate) or REGISTRATION.fullmatch(candidate):
        return False
    return bool(
        candidate.startswith("[")
        or candidate.isdigit()
        or (any(c.isalpha() for c in candidate) and any(c.isdigit() for c in candidate))
    )


def _code_spans(value: str, subject_has_auth: bool, field: str) -> list[tuple[int, int]]:
    spans = []
    cues = list(AUTH.finditer(value))
    for match in CODE.finditer(value):
        candidate = match.group()
        if not _is_code_candidate(candidate):
            continue
        near_cue = any(
            (0 <= match.start() - cue.end() <= 120 and
             not BUSINESS.search(value[cue.end():match.start()]) and
             not APPOINTMENT.search(value[cue.end():match.start()]) and
             not REQUEST.search(value[cue.end():match.start()])) or
            (0 <= cue.start() - match.end() <= 30 and
             not BUSINESS.search(value[match.end():cue.start()]))
            for cue in cues
        )
        subject_template = (
            field == "body" and subject_has_auth and match.start() < 90
            and bool(NOTIFICATION.search(value[:match.end()]))
            and not BUSINESS.search(value[:match.start()])
            and not APPOINTMENT.search(value[:match.start()])
        )
        if near_cue or subject_template:
            spans.append(match.span())
    for match in AUTH_VALUE.finditer(value):
        group = "v1" if match.group("v1") is not None else "v2"
        if not match.group(group).startswith(REDACTED):
            spans.append(match.span(group))
    return spans


def _credential_spans(value: str) -> list[tuple[tuple[int, int], str]]:
    """Spans of explicit credential syntaxes; no minimum length when an indicator is present."""
    found: list[tuple[tuple[int, int], str]] = []
    for pattern, rule, group in (
        (TOKEN, "authentication_token", 1), (CREDENTIAL_KV, "credential_value", 1),
        (CREDENTIAL_IS, "credential_value", 1), (AUTHORIZATION, "authorization_header", 1),
        (BEARER, "bearer_token", 1), (BASIC_PADDED, "basic_credentials", 1),
        (JWT, "jwt_token", 0), (PEM, "pem_block", 0),
    ):
        for match in pattern.finditer(value):
            if pattern in (TOKEN, CREDENTIAL_KV):  # quoted or bare alternative of _VALUE
                group = 1 if match.group(1) is not None else 2
            found.append((match.span(group), rule))
    return found


def _sensitive_url(link: str, reset_context: bool) -> bool:
    return bool(
        SENSITIVE_URL_PARAM.search(link)
        or (reset_context and re.search(r"reset|password|verify|auth|token|connexion", link, re.I))
    )


def residual_findings(clean: Mapping[str, str], subject_has_auth: bool) -> list[str]:
    """Rule names of sensitive patterns still present after sanitization (content-free)."""
    findings = []
    for name, value in clean.items():
        if _credential_spans(value):
            findings.append(f"residual_credential:{name}")
        if BEARER_AMBIGUOUS.search(value):
            findings.append(f"ambiguous_bearer:{name}")
        if PEM_OPEN.search(value):
            findings.append(f"residual_key_block:{name}")
        auth_context = bool(AUTH.search(value) or (name == "body" and subject_has_auth))
        if any(_sensitive_url(m.group(), auth_context) for m in URL.finditer(value)):
            findings.append(f"residual_link:{name}")
        if auth_context and any(_is_code_candidate(m.group()) for m in CODE.finditer(value)):
            findings.append(f"residual_code:{name}")
        if auth_context and SPACED_DIGITS.search(value):
            findings.append(f"residual_spaced_digits:{name}")
        if any(not (m.group("v1") or m.group("v2") or "").startswith(REDACTED)
               for m in AUTH_VALUE.finditer(value)):
            findings.append(f"residual_auth_value:{name}")
    return findings


_JSON_ESCAPE = re.compile(r'\\(?:u([0-9a-fA-F]{4})|(["\\/bfnrt]))')
_JSON_CHARS = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def scan_outbound_text(text: str) -> list[str]:
    """Final check on the exact text that will be serialized into a model request.

    The prompt embeds the email as JSON, so string escapes are decoded first: ``\\n`` must be
    seen as a line break (as the model will read it), not as two characters.
    """
    decoded = _JSON_ESCAPE.sub(
        lambda m: chr(int(m.group(1), 16)) if m.group(1) else _JSON_CHARS[m.group(2)], text)
    # Phase 4.2.2: literal escapes left after JSON decoding (``api_key``) are decoded too.
    unescaped, stable, invalid = decode_text(decoded)
    canonical = INVISIBLE.sub("", unicodedata.normalize("NFKC", unescaped))
    findings = residual_findings({"request": canonical}, False)
    if not stable:
        findings.append("nested_encoding:request")
    if invalid:
        findings.append("invalid_escape_sequence:request")
    if UNSUPPORTED_ESCAPE.search(unescaped):
        findings.append("unsupported_escape_sequence:request")
    if unescaped != decoded and BIDI_CONTROL.search(unescaped):
        findings.append("escaped_control_characters:request")
    if CONTROL_CHARACTERS.search(unescaped):
        findings.append("control_characters:request")
    return findings


def _verified_auth_only(
    original: dict[str, str], clean: dict[str, str], sender_trusted: bool
) -> bool:
    subject = clean["subject"]
    subject_ok = bool(AUTH_ONLY_SUBJECT.fullmatch(subject)) or (
        sender_trusted and subject.strip().casefold() in ("", "suivi")
    )
    return bool(
        subject_ok
        and AUTH_ONLY_BODY.fullmatch(clean["body"])
        and not original["quoted_history"].strip()
        and not original["attachment_name"].strip()
        and re.fullmatch(r"[^@\s<>]+@[^@\s<>]+", original["sender"])
        and not AUTH.search(original["sender"])
        and not _credential_spans(original["sender"])
    )


def _redact(value: str, spans: list[tuple[int, int]]) -> tuple[str, int]:
    if not spans:
        return value, 0
    merged: list[list[int]] = []
    for start, end in sorted(set(spans)):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    result = value
    for start, end in reversed(merged):
        result = result[:start] + REDACTED + result[end:]
    return result, len(merged)


def _hold(rules, reason: str, diagnostics=(), email=None, count: int = 0) -> SecurityScreen:
    return SecurityScreen("review", dict(email if email is not None else _EMPTY),
                          tuple(dict.fromkeys(rules)), reason, count, tuple(diagnostics))


def screen_authentication(
    email, *, trusted_senders: frozenset[str] = frozenset()
) -> SecurityScreen:
    """Bypass clear auth-only mail, redact mixed mail, and hold uncertain mail. Never raises."""
    try:
        return _screen(email, trusted_senders)
    except Exception as exc:  # noqa: BLE001 - fail closed; the message is never echoed
        return _hold(("screen_internal_error",), "Screening failed; no inference is allowed.",
                     (f"exception:{type(exc).__name__}",))


def _screen(email, trusted_senders) -> SecurityScreen:
    if not isinstance(email, Mapping):
        return _hold(("malformed_message",), "Message is not a field mapping; no inference is allowed.",
                     (f"message_type:{type(email).__name__}",))
    unsupported = [
        f"{name}:{type(email.get(name)).__name__}" for name in FIELDS
        if email.get(name) is not None and not isinstance(email.get(name), str)
    ]
    if unsupported:
        # Content is dropped, not stringified: str() of a container could carry the secret.
        return _hold(("unsupported_field_type",), "Unsupported field type; no inference is allowed.",
                     unsupported)
    raw = {name: email.get(name) or "" for name in FIELDS}
    suspicious = []
    if any(BIDI_CONTROL.search(value) for value in raw.values()):
        suspicious.append("suspicious_control_characters")
    if any(OBFUSCATED_RUN.search(value) for value in raw.values()):
        suspicious.append("obfuscated_token")
    if any(ENCODED_ENTITIES.search(value) for value in raw.values()):
        suspicious.append("encoded_entities")
    original: dict[str, str] = {}
    for name, value in raw.items():
        decoded, stable, invalid = decode_text(value)
        if not stable:
            suspicious.append("nested_encoding")
        if invalid:
            suspicious.append("invalid_escape_sequence")
        if UNSUPPORTED_ESCAPE.search(decoded):
            suspicious.append("unsupported_escape_sequence")
        # Phase 4.2.2: controls or hidden characters produced by decoding are suspicious too.
        if decoded != value and BIDI_CONTROL.search(decoded):
            suspicious.append("suspicious_control_characters")
        if decoded != value and OBFUSCATED_RUN.search(decoded):
            suspicious.append("obfuscated_token")
        # Phase 4.2.2 closure: raw or decoded non-printing controls (NUL, backspace, ESC, DEL,
        # C1, ...) are held; tab, line feed and carriage return remain ordinary formatting.
        if CONTROL_CHARACTERS.search(decoded) or ("�" in decoded and "�" not in value):
            # U+FFFD produced by decoding means a reference to an invalid code point (e.g. &#0;).
            suspicious.append("control_characters")
        original[name] = INVISIBLE.sub("", unicodedata.normalize("NFKC", decoded))
    suspicious = list(dict.fromkeys(suspicious))
    canonicalized = [name for name in FIELDS if original[name] != raw[name]]
    clean = original.copy()
    subject_has_auth = bool(AUTH.search(original["subject"]))
    sender_trusted = original["sender"].casefold() in {x.casefold() for x in trusted_senders}
    current_auth = bool(AUTH.search(original["subject"] + "\n" + original["body"]))
    auth_fields = [name for name in FIELDS if AUTH.search(original[name])]
    rules: list[str] = []
    if canonicalized:
        rules.append("canonicalized_input")
    count = 0
    for name in FIELDS:
        value = original[name]
        spans = _code_spans(value, subject_has_auth, name)
        reset_context = bool(AUTH.search(value) or (name == "body" and subject_has_auth))
        for match in URL.finditer(value):
            if _sensitive_url(match.group(), reset_context):
                spans.append(match.span())
                rules.append("authentication_link")
        for span, rule in _credential_spans(value):
            spans.append(span)
            rules.append(rule)
        clean[name], n = _redact(value, spans)
        count += n
        if n:
            rules.append("authentication_secret")
            if name == "quoted_history":
                rules.append("quoted_authentication")
            if name == "sender":
                rules.append("sender_authentication")
    current = original["subject"] + "\n" + original["body"] + "\n" + original["attachment_name"]
    business = bool(BUSINESS.search(current) or APPOINTMENT.search(current))
    if sender_trusted:
        rules.append("trusted_sender_signal")
    template = bool(NOTIFICATION.search(original["subject"] + " " + original["body"]))
    if template:
        rules.append("notification_template_signal")
    if any(PEM_OPEN.search(value) for value in clean.values()):
        suspicious.append("unterminated_key_block")
    if suspicious:
        rules.extend(suspicious)
        return _hold(rules, "Unsupported or suspicious input format; no inference is allowed.",
                     suspicious, clean, count)
    sender_sensitive = bool(AUTH.search(original["sender"]) or _credential_spans(original["sender"]))
    residual = residual_findings(clean, subject_has_auth)
    if sender_sensitive or residual:
        rules.append("incomplete_sanitization")
        return _hold(rules, "Sensitive content may remain; no inference is allowed.",
                     residual or ("sender_sensitive",), clean, count)
    opaque = []
    for name, value in clean.items():
        context = bool(AUTH.search(value) or _credential_spans(original[name]))
        for match in OPAQUE_BLOB.finditer(value):
            labelled = BUSINESS_REF_LABEL.search(value[max(0, match.start() - 40):match.start()])
            if context or not labelled or name == "attachment_name":
                opaque.append(f"opaque_content:{name}")
    if opaque:
        # Not redacted: the run may be a legitimate reference. A human decides; no inference.
        rules.append("opaque_content_unverified")
        return _hold(rules, "Opaque encoded content cannot be verified; held for human review.",
                     tuple(dict.fromkeys(opaque)), clean, count)
    if count and business:
        rules.append("mixed_business_request")
        return SecurityScreen("redact", clean, tuple(dict.fromkeys(rules)),
                              "Authentication content redacted; business request retained for review.", count)
    if count and current_auth and _verified_auth_only(original, clean, sender_trusted):
        return SecurityScreen("bypass", clean, tuple(dict.fromkeys(rules)),
                              "Confident authentication-only notification; inference bypassed.", count)
    if count or auth_fields or (sender_trusted and template):
        rules.append("uncertain_authentication")
        return _hold(rules, "Security-sensitive content requires conservative review.", (), clean, count)
    return SecurityScreen("pass", clean, ("canonicalized_input",) if canonicalized else (),
                          "No authentication signal detected.")
