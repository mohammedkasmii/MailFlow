"""Facts-first output contract checks shared by the Studio package validator and the Gemini harness.

``validate`` checks a value against the JSON-Schema subset used by workspace-studio/OUTPUT_SCHEMA.json.
``output_violations`` adds the semantic rules MailFlow applies after any model response: grounded
evidence, cross-field rules, request-identifier rules. Checks are content-free in their messages
except for the label passed by the caller. Exact quote matching: typographic normalisation is a
known, deferred refinement (Phase 4.2 roadmap note).
"""
from __future__ import annotations

import json
import re

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def type_ok(value, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    return isinstance(value, TYPES[name]) and not (name == "string" and isinstance(value, bool))


def validate(value, schema: dict, path: str = "$") -> list[str]:
    errors = []
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: const")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: not in enum")
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(type_ok(value, n) for n in names):
            return errors + [f"{path}: type"]
    if isinstance(value, dict):
        props = schema.get("properties", {})
        errors += [f"{path}.{k}: required" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            errors += [f"{path}.{k}: unexpected" for k in value if k not in props]
        for k, v in value.items():
            if k in props:
                errors += validate(v, props[k], f"{path}.{k}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10**9):
            errors.append(f"{path}: item count")
        for i, v in enumerate(value):
            errors += validate(v, schema.get("items", {}), f"{path}[{i}]")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10**9):
            errors.append(f"{path}: length")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: pattern")
    return errors


def provider_to_canonical(light, schema_version: str):
    """Map a response to the lightweight provider schema onto the canonical contract.

    The only difference is ``schema_version``, which the lightweight schema does not request: it is added
    here. Nothing is renamed, defaulted or repaired; a value the model sent itself is kept (and then judged
    by the full contract), and a non-object response is returned unchanged so it stays a visible failure.
    """
    if not isinstance(light, dict):
        return light
    return {"schema_version": schema_version, **light}


def output_violations(label: str, inp: dict, out, schema: dict, sub_parent: dict) -> list[str]:
    """All MailFlow rules for one model output ``out`` produced for input ``inp``."""
    problems = [f"{label} {e}" for e in validate(out, schema)]
    if problems:
        return problems
    sources = {"SUBJECT": inp["subject"], "CURRENT_BODY": inp["current_body"], "QUOTED_HISTORY": inp["quoted_history"],
               "ATTACHMENT_METADATA": " ".join(f"{a['name']} {a.get('mime_type') or ''}" for a in inp["attachments"])}
    ev = {e["evidence_id"]: e for e in out["evidence"]}
    if len(ev) != len(out["evidence"]):
        problems.append(f"{label} duplicate evidence id")
    for e in out["evidence"]:
        if e["source"] == "DOCUMENT_CONTENT" or e["quote"] not in sources.get(e["source"], ""):
            problems.append(f"{label} {e['evidence_id']} quote not found in {e['source']}")
    facts = [out["attachment_mentioned_but_missing"], out["document_analysis_needed"],
             out["reminder_signals"]["is_reminder"], out["reminder_signals"]["reminder_count_stated"]]
    facts += [v for v in out["urgency_facts"].values() if isinstance(v, dict)]
    for f in facts:
        if any(i not in ev for i in f["evidence_ids"]) or (f["value"] not in (None, False) and not f["evidence_ids"]):
            problems.append(f"{label} fact without valid evidence")
    for r in out["business_references"]:
        if r["value"] not in sources[r["source"]]:
            problems.append(f"{label} reference not in its declared source")
    if out["primary_category_id"] not in out["category_ids"]:
        problems.append(f"{label} primary not in categories")
    if any(sub_parent[x] not in out["category_ids"] for x in out["subcategory_ids"]):
        problems.append(f"{label} subcategory outside selected categories")
    if {a["name"] for a in out["attachments"]} != {a["name"] for a in inp["attachments"]}:
        problems.append(f"{label} attachments differ from input")
    if out["requires_review"] != bool(out["review_reasons"]):
        problems.append(f"{label} requires_review inconsistent with reasons")
    if out["message_ref"] != inp["message_ref"]:
        problems.append(f"{label} message_ref does not echo the input")
    visible = out["email_summary_fr"] + json.dumps(out["evidence"], ensure_ascii=False)
    if "[CODE_FICTIF]" in visible or "[AUTH_REDACTED]" in visible:
        problems.append(f"{label} secret placeholder reproduced")
    reasons = set(out["review_reasons"])
    needed = out["document_analysis_needed"]["value"]
    missing = out["attachment_mentioned_but_missing"]["value"]
    if (needed is True) != ("ATTACHMENT_CONTENT_NEEDED" in reasons):
        problems.append(f"{label} document_analysis_needed and ATTACHMENT_CONTENT_NEEDED disagree")
    if needed is True and not out["requires_review"]:
        problems.append(f"{label} document analysis needed without human review")
    if needed is True and not inp["attachments"] and missing is not True:
        problems.append(f"{label} document analysis needed with no attachment present or announced")
    if (missing is True) != ("MISSING_ATTACHMENT" in reasons):
        problems.append(f"{label} attachment_mentioned_but_missing and MISSING_ATTACHMENT disagree")
    ids = out["request_identifiers"]
    current_text = inp["subject"] + "\n" + inp["current_body"]
    groups = [set(ids["current"]), set(ids["superseded"]), set(ids["related_historical"])]
    if groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2]:
        problems.append(f"{label} an identifier appears in more than one request_identifiers list")
    if any(x not in current_text for x in ids["current"] + ids["superseded"]):
        problems.append(f"{label} current/superseded identifier not in the current subject or body")
    if any(x not in inp["quoted_history"] or x in current_text for x in ids["related_historical"]):
        problems.append(f"{label} related_historical identifier not found only in quoted history")
    if ids["superseded"] and not ids["current"]:
        problems.append(f"{label} superseded identifier without a current identifier")
    if (out["business_action_required"] is None and set(out["intent_ids"]) != {"TRANSMIT_DOCUMENT"}
            and not reasons & {"MISSING_CONTEXT", "AMBIGUOUS_REQUEST"}):
        problems.append(f"{label} unknown action without MISSING_CONTEXT or AMBIGUOUS_REQUEST review")
    return problems
