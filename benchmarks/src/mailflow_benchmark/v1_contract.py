"""MailFlow V1 classification contract (owner-approved scope, 1 December 2026).

Gemini produces 12 semantic fields (PROVIDER_SCHEMA). Python owns every deterministic responsibility:
message reference, record version, attachment metadata and document-type candidates (filename/MIME only, never
proof of content), evidence identifiers and quote verification, the review flag, document-analysis status, the
provisional P1–P4 priority and cross-field consistency. The historical 55-field canonical contract is untouched;
V1 produces its own record (RECORD_VERSION) and never fills the canonical contract with invented defaults.

Validation:
- HARD rules (contract invalid): types/required fields, unknown or inconsistent identifiers, counts, empty or
  over-long summary. A contract-invalid output gets no priority and is routed to review.
- SOFT findings (contract stays valid; the email is routed to review where relevant): missing or unverified
  quotes, history-only quotes, unknown action without a reason, a same-day claim without deadline text.
Diagnostics are stable rule codes plus field paths, never values.

Priority follows priority_rules.json → facts_then_policy.draft_mapping (PROPOSED, PENDING_VALIDATION). Floors and
thresholds stay disabled. Only VERIFIED facts (quote found in the subject or current body, typographic
normalisation only) can raise priority; an unverified positive urgency fact never escalates, is never turned into
false, keeps the email visible (never P4) and routes it to review.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

from .output_contract import validate

RECORD_VERSION = "mailflow-v1-record/0.1.0"
RULE_STATUS = "PROPOSED_PENDING_VALIDATION (priority_rules.json facts_then_policy.draft_mapping)"
DISABLED_RULES = ["FLOOR_DEVIS_ACTIF and other category floors (PENDING_HUMAN_VALIDATION, production_enabled=false)",
                  "reminder thresholds and grouping (null until Q-28)", "legal_or_judicial signal (deferred, D2)"]
INTENTS = ("REQUEST_EXPERTISE", "REQUEST_VALIDATION", "TRANSMIT_DOCUMENT", "REQUEST_DOCUMENT", "REQUEST_PUBLICATION",
           "REQUEST_CORRECTION", "REQUEST_STATUS", "REMINDER", "COMPLAINT", "CANCEL", "CONFIRMATION", "INFORMATION",
           "DELIVERY_FAILURE", "SECURITY_NOTIFICATION", "UNKNOWN")
MODEL_REVIEW_REASONS = ("AMBIGUOUS_REQUEST", "MULTIPLE_REQUESTS", "MULTIPLE_DOSSIERS", "MISSING_CONTEXT",
                        "MISSING_ATTACHMENT", "CONFLICTING_INFORMATION", "SUSPECTED_INSTRUCTION_IN_EMAIL",
                        "UNCERTAIN_CATEGORY", "ATTACHMENT_CONTENT_NEEDED")
FACTS = ("vehicle_immobilised", "complaint_or_escalation", "is_reminder")
URGENCY_FACTS = ("vehicle_immobilised", "complaint_or_escalation")
DOC_TYPES = ("DOC_CONSTAT", "DOC_DECLARATION", "DOC_CARTE_GRISE", "DOC_PV", "DOC_CONTRAT", "DOC_PERMIS", "DOC_DEVIS",
             "DOC_DEVIS_ADDITIF", "DOC_FACTURE", "DOC_FFT", "DOC_RAPPORT", "DOC_PEC", "DOC_QUITTANCE",
             "DOC_LETTRE_IRREVOCABLE", "DOC_PHOTOS", "DOC_EXCEL", "DOC_COMPTABILITE", "DOC_AUTRE", "DOC_INCONNU")
_FACT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["value", "quote"],
                "properties": {"value": {"type": ["boolean", "null"]}, "quote": {"type": ["string", "null"]}}}
PROVIDER_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["primary_category_id", "category_ids", "subcategory_ids", "summary_fr", "action_required",
                 "requested_actions", "request_quote", "deadline", "vehicle_immobilised", "complaint_or_escalation",
                 "is_reminder", "review_reasons"],
    "properties": {
        "primary_category_id": {"type": "string", "description": "Identifiant CAT_ de la liste des instructions."},
        "category_ids": {"type": "array", "items": {"type": "string"}},
        "subcategory_ids": {"type": "array", "items": {"type": "string"}},
        "summary_fr": {"type": "string"},
        "action_required": {"type": ["boolean", "null"]},
        "requested_actions": {"type": "array", "items": {"type": "string",
                                                         "description": "Valeurs : " + " | ".join(INTENTS)}},
        "request_quote": {"type": ["string", "null"]},
        "deadline": {"type": "object", "additionalProperties": False, "required": ["today_or_past", "text"],
                     "properties": {"today_or_past": {"type": ["boolean", "null"]},
                                    "text": {"type": ["string", "null"]}}},
        "vehicle_immobilised": _FACT_SCHEMA,
        "complaint_or_escalation": _FACT_SCHEMA,
        "is_reminder": _FACT_SCHEMA,
        "review_reasons": {"type": "array", "items": {"type": "string",
                                                      "description": "Valeurs : " + " | ".join(MODEL_REVIEW_REASONS)}},
    },
}
DOC_RELEVANT_TYPES = {"DOC_DEVIS", "DOC_DEVIS_ADDITIF", "DOC_FACTURE", "DOC_LETTRE_IRREVOCABLE", "DOC_QUITTANCE"}
DOC_RELEVANT_CATEGORIES = {"CAT_DEVIS", "CAT_FACTURE"}
DOC_RELEVANT_SUBCATEGORIES = {"SUB_ARRET_VALEURS", "SUB_LETTRE_IRREVOCABLE_EPAVE"}
# filename keyword -> document-type CANDIDATE (first match wins; never proof of content)
FILENAME_KEYWORDS = (
    (("additif", "complement", "complementaire", "supplement"), "DOC_DEVIS_ADDITIF"),
    (("devis", "chiffrage"), "DOC_DEVIS"),
    (("facture",), "DOC_FACTURE"),
    (("irrevocable",), "DOC_LETTRE_IRREVOCABLE"),
    (("quittance",), "DOC_QUITTANCE"),
    (("carte_grise", "cartegrise", "certificat_immatriculation"), "DOC_CARTE_GRISE"),
    (("prise_en_charge", "pec"), "DOC_PEC"),
    (("rapport",), "DOC_RAPPORT"),
    (("constat",), "DOC_CONSTAT"),
    (("fin_travaux", "fft"), "DOC_FFT"),
    (("photo", "img"), "DOC_PHOTOS"),
)
# Conservative, explicit cues that a verified quote must contain to SUPPORT a positive fact (accent/case folded).
# Without a cue the quote may exist but does not establish the fact: the prediction stays unconfirmed, the email
# goes to review and the fact never raises priority. Small on purpose; no semantic model.
SUPPORT_CUES = {
    "vehicle_immobilised": ("immobilis", "fourriere", "bloque", "ne roule plus", "ne peut plus rouler", "non roulant",
                            "hors d'usage"),
    "complaint_or_escalation": ("reclam", "contest", "plainte", "direction", "mediateur", "escalad", "inadmissible",
                                "mise en demeure", "insatisf"),
    "is_reminder": ("relance", "rappel", "toujours pas", "toujours rien", "sans retour", "sans reponse",
                    "a nouveau", "de nouveau", "attendons toujours"),
}
DEADLINE_SUPPORTED_BASES = ("same_day_phrase", "past_phrase", "explicit_date")
# Evidence polarity, applied only where a fact or the deadline can establish P1 on its own. A cue inside clearly
# negated, conditional/hypothetical, interrogative or ended wording does not support the fact: the prediction stays
# visible but unconfirmed ("ambiguous"), the email goes to review and the fact never raises priority. Scope is the
# sentence (split on . ; : ! ? and line breaks) and the sub-clause (split on commas and coordinating conjunctions)
# around each cue found inside the quote, so unrelated negation elsewhere in the email does not negate an affirmative
# statement. Deliberately small and conservative; not a general French interpreter.
P1_EVIDENCE_FACTS = ("vehicle_immobilised", "complaint_or_escalation")
_CUE_RE = {fact: re.compile(r"(?<![a-z])(?:" + "|".join(re.escape(c) for c in SUPPORT_CUES[fact]) + ")")
           for fact in P1_EVIDENCE_FACTS}
_DEADLINE_CUE_RE = re.compile(r"(?<![a-z])(?:depasse|hier(?![a-z])|en retard|etait attendu|expire|aujourd'hui|"
                              r"ce jour(?![a-z])|ce soir|avant midi|cet apres-midi|ce matin|dans la journee)"
                              r"|\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b")
_NEGATION_RE = re.compile(r"(?<![a-z])(?:n'|(?:ne|pas|jamais|aucune?|non|ni|sans|nullement|guere)(?![a-z]))")
_NEGATION_NEAR_RE = re.compile(r"(?<![a-z])(?:n'|(?:ne|pas|jamais|aucune?|non|ni|sans|nullement|guere|plus)(?![a-z]))")
_ENDED_RE = re.compile(r"(?<![a-z])(?:levees?|leves?|fin d(?:e(?![a-z])|'))")
_HYPOTHETICAL_RE = re.compile(r"(?<![a-z])(?:si(?![a-z'])|s'ils?(?![a-z])|au cas ou|en cas d(?:e(?![a-z])|')|"
                              r"dans le cas ou|le cas echeant|eventuel\w*|eventualite|pourr\w*|serai\w*|"
                              r"sera(?![a-z])|seront(?![a-z])|devrai\w*|risqu\w*|peut-etre|suppos\w*|probabl\w*|"
                              r"a condition)")
_POLITE_RE = re.compile(r"(?<![a-z])(?:si possible|dans la mesure du possible)(?![a-z])")
# Deadline path only: a polite request to DO something by a stated time ("Pouvez-vous valider le devis
# aujourd'hui ?") states an action deadline; it is not a doubt about it. The exemption needs the opener to be
# followed directly (clitic pronouns allowed) by an allow-listed action verb; any other request wording abstains.
# Facts keep the question rule ("Pouvez-vous confirmer que le vehicule est immobilise ?" abstains).
_REQUEST_OPENER_RE = re.compile(r"(?<![a-z])(?:pouvez-vous|pourriez-vous|peux-tu|pourrais-tu|"
                                r"vous serait-il possible de|serait-il possible de|est-il possible de|voudriez-vous|"
                                r"auriez-vous l'amabilite de|merci de|veuillez)(?![a-z])")
_ACTION_REQUEST_RE = re.compile(_REQUEST_OPENER_RE.pattern + r"\s+(?:(?:nous|me|le|la|les|lui|leur|y|en|bien)\s+"
                                r"|[ml]')*(?:valider|transmettre|envoyer|adresser|retourner|communiquer|"
                                r"faire parvenir|faire suivre|regler|payer|signer|deposer|fournir|remettre|traiter|"
                                r"repondre|rappeler|programmer|planifier|organiser|intervenir|proceder|finaliser|"
                                r"completer|expertiser)(?![a-z])")
# A request to CONFIRM or CHECK a state ("Pouvez-vous confirmer que le delai est depasse ?", "Merci de verifier que
# ...") asks whether the fact holds; it never establishes it, on any P1 path, with or without a question mark.
_VERIFY_RE = re.compile(r"(?<![a-z])(?:confirmer|confirmez|verifier|verifiez|controler|controlez|s'assurer|"
                        r"assurez-vous|preciser|precisez|indiquer|indiquez|nous dire|me dire|dites-nous|savoir si|"
                        r"est-ce qu(?:e(?![a-z])|'))(?![a-z])")
_SUBCLAUSE_RE = re.compile(r",|(?<![a-z])(?:et|mais|car|donc|puis|cependant|pourtant|toutefois)(?![a-z])")
_NEAR_TOKENS = 4
SAME_DAY = ("aujourd'hui", "ce jour", "ce soir", "avant midi", "cet apres-midi", "ce matin", "dans la journee")
PAST = ("depasse", "hier", "en retard", "etait attendu", "expire")
FUTURE = ("demain", "la semaine prochaine", "le mois prochain", "lundi prochain")


# -- helpers -------------------------------------------------------------------------------------------------
def normalise(text: str) -> str:
    """Typographic normalisation only (apostrophes, quotes, spaces), as allowed by the priority invariants."""
    text = (text or "").replace("’", "'").replace("‘", "'").replace("«", '"').replace("»", '"')
    text = text.replace("“", '"').replace("”", '"').replace(" ", " ").replace(" ", " ")
    return " ".join(text.split())


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", normalise(text).lower()) if not unicodedata.combining(c))


def _strs(value) -> set[str]:
    """String members of a list; anything else (null, dict, number, non-list) contributes nothing (never raises)."""
    return {x for x in value if isinstance(x, str)} if isinstance(value, list) else set()


def _sentences(text) -> list[str]:
    """Folded sentences of one email field (line breaks and . ; : ! ? end a sentence; '.'/':' before a digit do not)."""
    out = []
    for line in (text or "").splitlines():
        out += [x.strip() for x in re.split(r"(?<=[;!?])|(?<=[.:])(?!\d)", _fold(line)) if x.strip()]
    return out


def _cue_blocked(sentence: str, cue: re.Match, masked: str, request: bool) -> bool:
    """Is this cue occurrence in negated, ended, conditional/hypothetical or interrogative wording?"""
    if sentence.endswith("?") and not request:
        return True
    before = masked[:cue.start()]
    starts = [m.end() for m in _SUBCLAUSE_RE.finditer(before)]
    nxt = _SUBCLAUSE_RE.search(masked, cue.end())
    clause = masked[starts[-1] if starts else 0:nxt.start() if nxt else len(masked)]
    near = " ".join(before.split()[-_NEAR_TOKENS:])
    return bool(_NEGATION_RE.search(clause) or _ENDED_RE.search(clause) or _HYPOTHETICAL_RE.search(clause)
                or _NEGATION_NEAR_RE.search(near) or _HYPOTHETICAL_RE.search(before) or _VERIFY_RE.search(before))


def _context_blocked(quote: str, email: dict, cue_re: re.Pattern, *, requests: bool = False) -> bool:
    """Look at the sentences of the current message (subject, current body) that contain the quote and check every
    cue occurrence inside the quote. Not found by sentence (e.g. odd punctuation) -> blocked (abstain)."""
    q, found = _fold(quote), False
    for field in ("subject", "current_body"):
        sentences = _sentences(email.get(field))
        text, spans, pos = " ".join(sentences), [], 0
        for sentence in sentences:
            spans.append((pos, pos + len(sentence)))
            pos += len(sentence) + 1
        start = text.find(q) if q else -1
        while start != -1:
            found, end = True, start + len(q)
            for sentence, (a, b) in zip(sentences, spans):
                if a >= end or b <= start:
                    continue
                masked = _POLITE_RE.sub(lambda m: " " * len(m.group()), sentence)
                request = requests and bool(_ACTION_REQUEST_RE.search(masked)) and not _VERIFY_RE.search(masked)
                if request:
                    masked = _REQUEST_OPENER_RE.sub(lambda m: " " * len(m.group()), masked)
                cues = list(cue_re.finditer(masked))
                for m in cues:  # the cue words themselves (e.g. "ne roule plus", "non roulant") are not markers
                    masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
                if any(_cue_blocked(sentence, m, masked, request) for m in cues
                       if m.start() < end - a and m.end() > start - a):
                    return True
            start = text.find(q, start + 1)
    return not found


def evidence_support(fact: str, quote, email: dict) -> str:
    """For a located quote of a positive fact: 'supported', 'insufficient' (no explicit cue) or 'ambiguous' (cue in
    negated/conditional/interrogative/ended wording). The reminder fact keeps its plain cue rule (cannot set P1)."""
    if not isinstance(quote, str):
        return "insufficient"
    folded = _fold(quote)
    if fact not in P1_EVIDENCE_FACTS:
        return "supported" if any(cue in folded for cue in SUPPORT_CUES.get(fact, ())) else "insufficient"
    if not _CUE_RE[fact].search(folded):
        return "insufficient"
    return "ambiguous" if _context_blocked(quote, email, _CUE_RE[fact]) else "supported"


def deadline_support(text, email: dict, basis: str) -> str:
    """'supported' only for a deterministic basis whose whole-word cue is affirmative in the current message."""
    if basis not in DEADLINE_SUPPORTED_BASES or not isinstance(text, str) or not _DEADLINE_CUE_RE.search(_fold(text)):
        return "insufficient"
    return "ambiguous" if _context_blocked(text, email, _DEADLINE_CUE_RE, requests=True) else "supported"


def locate_quote(quote, email: dict) -> str:
    """CURRENT_BODY / SUBJECT (verified), QUOTED_HISTORY (history only) or NOT_FOUND; ABSENT when no quote."""
    if not isinstance(quote, str) or not quote.strip():
        return "ABSENT"
    q = normalise(quote)
    for source, field in (("SUBJECT", "subject"), ("CURRENT_BODY", "current_body"), ("QUOTED_HISTORY", "quoted_history")):
        if q in normalise(email.get(field) or ""):
            return source
    return "NOT_FOUND"


def resolve_deadline(text, message_dt: datetime) -> tuple[bool | None, str]:
    """Deterministic, message-relative resolution of "today or past". Never uses the execution date."""
    if not isinstance(text, str) or not text.strip():
        return None, "absent"
    folded = _fold(text)
    if any(k in folded for k in PAST):
        return True, "past_phrase"
    m = re.search(r"\b(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\b", folded)
    if m:
        day, month = int(m.group(1)), int(m.group(2))
        year = int(m.group(3)) if m.group(3) else message_dt.year
        year = year + 2000 if year < 100 else year
        try:
            return date(year, month, day) <= message_dt.date(), "explicit_date"
        except ValueError:
            return None, "invalid_date"
    if any(k in folded for k in SAME_DAY):
        return True, "same_day_phrase"
    if any(k in folded for k in FUTURE):
        return False, "future_phrase"
    return None, "relative_or_unresolved"


def doc_type_candidate(name: str, mime_type) -> tuple[str, str]:
    folded = _fold(name or "").replace("-", "_").replace(" ", "_")
    for keywords, doc in FILENAME_KEYWORDS:
        if any(re.search(rf"(?<![a-z]){re.escape(k)}", folded) for k in keywords):
            return doc, "FILENAME_ONLY"
    if isinstance(mime_type, str) and mime_type.startswith("image/"):
        return "DOC_PHOTOS", "MIME_ONLY"
    return "DOC_INCONNU", "NONE"


# -- validation ----------------------------------------------------------------------------------------------
def _schema_codes(output) -> list[str]:
    codes = []
    for message in validate(output, PROVIDER_SCHEMA):
        path, _, rule = message.partition(": ")
        path = re.sub(r"\[\d+\]", "[]", path)
        codes.append(f"V1-H-SCHEMA-{rule.strip().upper().replace(' ', '-')}:{path}")
    return codes


def validate_v1(output, email: dict, categories: set[str], sub_parent: dict[str, str]) -> tuple[list[str], list[str]]:
    """(hard violations, soft findings) as stable 'RULE:path' codes (no values)."""
    if not isinstance(output, dict):
        return ["V1-H-SCHEMA-TYPE:$"], []
    hard = _schema_codes(output)
    soft: list[str] = []
    prim, cats, subs = output.get("primary_category_id"), output.get("category_ids"), output.get("subcategory_ids")
    if isinstance(prim, str) and prim not in categories:
        hard.append("V1-H-UNKNOWN-CATEGORY:$.primary_category_id")
    if isinstance(cats, list):
        if any(not isinstance(c, str) or c not in categories for c in cats):
            hard.append("V1-H-UNKNOWN-CATEGORY:$.category_ids[]")
        if not 1 <= len(cats) <= 4:
            hard.append("V1-H-CATEGORY-COUNT:$.category_ids")
        if isinstance(prim, str) and prim not in cats:
            hard.append("V1-H-PRIMARY-NOT-IN-CATEGORIES:$.primary_category_id")
    if isinstance(subs, list):
        if any(not isinstance(s, str) or s not in sub_parent for s in subs):
            hard.append("V1-H-UNKNOWN-SUBCATEGORY:$.subcategory_ids[]")
        if len(subs) > 6:
            hard.append("V1-H-SUBCATEGORY-COUNT:$.subcategory_ids")
        if isinstance(cats, list) and any(isinstance(s, str) and s in sub_parent and sub_parent[s] not in cats for s in subs):
            hard.append("V1-H-SUBCATEGORY-PARENT:$.subcategory_ids[]")
    acts = output.get("requested_actions")
    if isinstance(acts, list):
        if any(not isinstance(a, str) or a not in INTENTS for a in acts):
            hard.append("V1-H-UNKNOWN-INTENT:$.requested_actions[]")
        if not 1 <= len(acts) <= 4:
            hard.append("V1-H-INTENT-COUNT:$.requested_actions")
    reasons = output.get("review_reasons")
    if isinstance(reasons, list) and any(not isinstance(r, str) or r not in MODEL_REVIEW_REASONS for r in reasons):
        hard.append("V1-H-UNKNOWN-REVIEW-REASON:$.review_reasons[]")
    summary = output.get("summary_fr")
    if isinstance(summary, str) and not summary.strip():
        hard.append("V1-H-SUMMARY-EMPTY:$.summary_fr")
    if isinstance(summary, str) and len(summary) > 400:
        hard.append("V1-H-SUMMARY-TOO-LONG:$.summary_fr")

    # soft findings (evidence and consistency); only on well-typed parts
    for fact in FACTS:
        item = output.get(fact)
        if isinstance(item, dict):
            status = locate_quote(item.get("quote"), email)
            if item.get("value") is True and status == "ABSENT":
                soft.append(f"V1-S-FACT-TRUE-WITHOUT-QUOTE:$.{fact}")
            elif (item.get("value") is True and status in ("SUBJECT", "CURRENT_BODY")
                  and (support := evidence_support(fact, item.get("quote"), email)) != "supported"):
                soft.append(f"V1-S-QUOTE-DOES-NOT-SUPPORT:$.{fact}.quote" if support == "insufficient"
                            else f"V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL:$.{fact}.quote")
            elif status == "NOT_FOUND":
                soft.append(f"V1-S-QUOTE-NOT-FOUND:$.{fact}.quote")
            elif status == "QUOTED_HISTORY" and item.get("value") is True:
                soft.append(f"V1-S-QUOTE-ONLY-IN-HISTORY:$.{fact}.quote")
    deadline = output.get("deadline")
    if isinstance(deadline, dict):
        status = locate_quote(deadline.get("text"), email)
        if deadline.get("today_or_past") is True and status == "ABSENT":
            soft.append("V1-S-DEADLINE-TODAY-WITHOUT-TEXT:$.deadline")
        elif status == "NOT_FOUND":
            soft.append("V1-S-QUOTE-NOT-FOUND:$.deadline.text")
        elif status == "QUOTED_HISTORY" and deadline.get("today_or_past") is True:
            soft.append("V1-S-QUOTE-ONLY-IN-HISTORY:$.deadline.text")
        elif (deadline.get("today_or_past") is True and status in ("SUBJECT", "CURRENT_BODY")
              and (support := deadline_support(deadline.get("text"), email,
                                               resolve_deadline(deadline.get("text"), datetime(2000, 1, 1))[1]))
              != "supported"):
            soft.append("V1-S-QUOTE-DOES-NOT-SUPPORT:$.deadline.text" if support == "insufficient"
                        else "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL:$.deadline.text")
    if locate_quote(output.get("request_quote"), email) == "NOT_FOUND":
        soft.append("V1-S-QUOTE-NOT-FOUND:$.request_quote")
    if (output.get("action_required") is None and "action_required" in output and isinstance(reasons, list)
            and not {"MISSING_CONTEXT", "AMBIGUOUS_REQUEST"} & _strs(reasons) and acts != ["TRANSMIT_DOCUMENT"]):
        soft.append("V1-S-ACTION-UNKNOWN-WITHOUT-REASON:$.action_required")
    return sorted(set(hard)), sorted(set(soft))


# -- assembly ------------------------------------------------------------------------------------------------
def assemble(output, email: dict, hard: list[str], soft: list[str], message_dt: datetime, *,
             store_content: bool = False) -> dict:
    """The MailFlow V1 record: model semantics + Python-derived deterministic fields. ``store_content`` (D8) keeps
    the summary, quotes and filenames; it is only for fictional evaluation runs."""
    valid = not hard and isinstance(output, dict)
    out = output if isinstance(output, dict) else {}
    action = out.get("action_required") if valid else None
    reasons = _strs(out.get("review_reasons")) if valid else set()
    evidence, facts, unverified, contradicted = [], {}, [], []

    def add_evidence(field, quote):
        source = locate_quote(quote, email)
        if source == "ABSENT":
            return source
        evidence.append({"id": f"E{len(evidence) + 1}", "field": field, "source": source,
                         "verified": source in ("SUBJECT", "CURRENT_BODY"),
                         **({"quote": quote} if store_content else {})})
        return source

    add_evidence("request", out.get("request_quote")) if valid else None
    for fact in FACTS:
        item = out.get(fact) if valid and isinstance(out.get(fact), dict) else {}
        predicted = item.get("value") if item else None
        source = add_evidence(fact, item.get("quote")) if item else "ABSENT"
        verified = source in ("SUBJECT", "CURRENT_BODY")
        support = evidence_support(fact, item.get("quote"), email) if verified and predicted is True \
            else "not_applicable" if predicted is not True else "unverified"
        confirmed = True if predicted is True and support == "supported" else (False if predicted is False else None)
        facts[fact] = {"predicted": predicted, "quote_status": source, "support": support, "confirmed": confirmed}
        if fact in URGENCY_FACTS and predicted is True and support != "supported":
            unverified.append(fact)
    dl = out.get("deadline") if valid and isinstance(out.get("deadline"), dict) else {}
    dl_source = add_evidence("deadline", dl.get("text")) if dl else "ABSENT"
    resolution, basis = resolve_deadline(dl.get("text") if dl_source in ("SUBJECT", "CURRENT_BODY") else None, message_dt)
    predicted_dl = dl.get("today_or_past") if dl else None
    dl_support = deadline_support(dl.get("text"), email, basis) if dl_source in ("SUBJECT", "CURRENT_BODY") else None
    # a deterministic "today or past" also needs affirmative wording; a resolved future never raises priority
    confirmed_dl = (resolution if dl_source in ("SUBJECT", "CURRENT_BODY")
                    and (basis == "future_phrase" or (basis in DEADLINE_SUPPORTED_BASES
                                                     and (resolution is False or dl_support == "supported")))
                    else None)
    if predicted_dl is True and confirmed_dl is not True:
        unverified.append("deadline_today_or_past")
        if resolution is False:
            contradicted.append("deadline_today_or_past")
    facts["deadline_today_or_past"] = {"predicted": predicted_dl, "quote_status": dl_source,
                                       "support": ("supported" if confirmed_dl is True else
                                                   ("ambiguous" if dl_support == "ambiguous" else "insufficient")
                                                   if predicted_dl is True else "not_applicable"),
                                       "python_resolution": resolution, "resolution_basis": basis,
                                       "confirmed": confirmed_dl, "message_datetime": message_dt.isoformat()}

    # attachments (deterministic metadata) and document analysis (provisional policy, D5)
    items = []
    for att in email.get("attachments") or []:
        doc, doc_basis = doc_type_candidate(att.get("name", ""), att.get("mime_type"))
        items.append({**({"name": att.get("name")} if store_content else {}), "mime_type": att.get("mime_type"),
                      "document_type_candidate": doc, "candidate_basis": doc_basis, "content_analyzed": False})
    missing_reported = "MISSING_ATTACHMENT" in reasons
    cats = _strs(out.get("category_ids")) if valid else set()
    subs = _strs(out.get("subcategory_ids")) if valid else set()
    doc_basis_list = sorted({f"candidate:{i['document_type_candidate']}" for i in items
                             if i["document_type_candidate"] in DOC_RELEVANT_TYPES}
                            | {f"category:{c}" for c in cats & DOC_RELEVANT_CATEGORIES}
                            | {f"subcategory:{s}" for s in subs & DOC_RELEVANT_SUBCATEGORIES}
                            | ({"model:ATTACHMENT_CONTENT_NEEDED"} if "ATTACHMENT_CONTENT_NEEDED" in reasons else set()))
    if not items:
        needed = None if missing_reported else False
    elif not valid:
        needed = None
    else:
        needed = bool(doc_basis_list) and action is not False
    document = {"attachments_present": bool(items), "needed": needed, "needed_basis": doc_basis_list if needed else [],
                "completed": False, "status": ("awaited_missing" if missing_reported and not items else
                                               "to_read" if needed else "not_needed" if needed is False else "undetermined"),
                "missing_attachment_reported": missing_reported, "policy_status": "PROVISIONAL (D5)"}

    # review (independent of priority) and provisional priority
    review = set(reasons) - {"ATTACHMENT_CONTENT_NEEDED"}
    if not valid:
        review.add("CONTRACT_INVALID")
    if unverified:
        review.add("URGENCY_UNVERIFIED")
    if contradicted:
        review.add("URGENCY_CONTRADICTED")
    if "V1-S-ACTION-UNKNOWN-WITHOUT-REASON:$.action_required" in soft:
        review.add("ACTION_UNKNOWN_WITHOUT_REASON")
    p1 = [name for name, ok in (("deadline_today_or_past", confirmed_dl is True and action is True),
                                ("vehicle_immobilised", facts["vehicle_immobilised"]["confirmed"] is True and action is True),
                                ("complaint_or_escalation", facts["complaint_or_escalation"]["confirmed"] is True))
          if ok] if valid else []
    if not valid:
        level, basis_p = None, ["contract_invalid: no automatic priority, routed to review"]
    elif p1:
        level, basis_p = "P1", [f"supported:{x}" for x in p1]  # quote located AND explicit support
    elif action is True:
        level, basis_p = "P2", ["action_required_without_verified_p1_signal"]
    elif action is None:
        level, basis_p = "P3", ["action_unknown"]
    elif review or unverified:
        level, basis_p = "P3", ["no_action_but_review_or_unverified_signal (never P4)"]
    else:
        level, basis_p = "P4", ["no_action_no_review"]
    return {
        "record_version": RECORD_VERSION, "message_ref": email.get("message_ref"),
        "contract": {"valid": valid, "hard_violations": list(hard), "soft_findings": list(soft)},
        "classification": ({k: out.get(k) for k in ("primary_category_id", "category_ids", "subcategory_ids",
                                                    "requested_actions", "action_required")} if valid else None),
        **({"summary_fr": out.get("summary_fr") if valid else None} if store_content else {}),
        "summary_present": bool(valid and isinstance(out.get("summary_fr"), str) and out["summary_fr"].strip()),
        "facts": facts, "evidence": evidence,
        "attachments": {"present": bool(items), "count": len(items), "items": items},
        "document_analysis": document,
        "review": {"required": bool(review), "reasons": sorted(review)},
        "priority": {"level": level, "rule_status": RULE_STATUS, "basis": basis_p,
                     "escalation_withheld_unverified": sorted(unverified), "disabled_rules": DISABLED_RULES},
        "reminder": {"predicted": facts["is_reminder"]["predicted"], "quote_status": facts["is_reminder"]["quote_status"],
                     "grouping": "disabled (Q-28)"},
    }


# -- expected labels (projection of the canonical EVAL2 labels; no dataset change) -----------------------------
def expected_v1(canonical: dict) -> dict:
    model_reasons = set(canonical["review_reasons"]) - {"ATTACHMENT_CONTENT_NEEDED", "AUTHENTICATION_CONTENT", "OTHER"}
    return {
        "primary_category_id": canonical["primary_category_id"], "category_ids": canonical["category_ids"],
        "subcategory_ids": canonical["subcategory_ids"], "action_required": canonical["business_action_required"],
        "requested_actions": canonical["intent_ids"],
        "deadline_today_or_past": canonical["urgency_facts"]["deadline_today_or_past"]["value"],
        "vehicle_immobilised": canonical["urgency_facts"]["vehicle_immobilised"]["value"],
        "complaint_or_escalation": canonical["urgency_facts"]["escalation_or_complaint"]["value"],
        "is_reminder": canonical["reminder_signals"]["is_reminder"]["value"],
        "review_required": bool(model_reasons), "document_analysis_needed": canonical["document_analysis_needed"]["value"],
    }
