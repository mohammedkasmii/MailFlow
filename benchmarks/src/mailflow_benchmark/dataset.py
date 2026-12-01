from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from .catalog import Catalog

EMAIL_FIELDS = ("sender", "subject", "body", "quoted_history", "attachment_name")
_KNOWN_LOC = {"id", "scenario_id", "split", "annotation_status", "email", "expected",
              "primary_category_id", "category_ids", "priority", "business_action_required",
              "requires_review", *EMAIL_FIELDS}


class DatasetValidationError(ValueError):
    """Dataset rejected; the message names locations and error types only, never values."""


class Expected(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary_category_id: str
    category_ids: list[str] = Field(min_length=1)
    priority: str
    business_action_required: bool | None
    requires_review: bool


# Phase 4.2.2: identifiers are written to progress files, reports and some error paths, so they
# are restricted to a short uppercase code (e.g. DEV-001, CHAL-P421-07). A free-text identifier
# fails validation with a content-free error.
CASE_ID_PATTERN = r"^[A-Z][A-Z0-9]{0,9}(?:-[A-Z0-9]{1,24}){1,3}$"


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=CASE_ID_PATTERN, max_length=64)
    scenario_id: str = Field(pattern=CASE_ID_PATTERN, max_length=64)
    split: str
    annotation_status: str
    # Phase 4.2.1: values are not type-checked here so that a malformed field becomes a
    # per-message hold in the runner (content-free) instead of an exception carrying the value.
    email: dict[str, Any]
    expected: Expected

    @model_validator(mode="after")
    def check(self):
        if self.split not in ("development", "test") or self.annotation_status != "synthetic_provisional":
            raise ValueError("Invalid split or annotation status")
        if set(self.email) != set(EMAIL_FIELDS):
            raise ValueError("Email fields must be exact")
        return self


def _location(loc: tuple) -> str:
    parts = [str(x) if isinstance(x, int) or x in _KNOWN_LOC else "<unexpected_key>" for x in loc]
    return ".".join(parts) or "<case>"


def validate_cases(raw_cases) -> list[Case]:
    """Validate cases; on failure raise a content-free DatasetValidationError (no chained cause)."""
    if not isinstance(raw_cases, list):
        raise DatasetValidationError("Dataset 'cases' must be a list")
    cases, problems = [], []
    for index, raw in enumerate(raw_cases):
        try:
            cases.append(Case.model_validate(raw))
        except ValidationError as exc:
            errors = exc.errors(include_url=False, include_context=False, include_input=False)
            problems.extend(f"case[{index}].{_location(e['loc'])}: {e['type']}" for e in errors)
    if problems:
        raise DatasetValidationError("Dataset validation failed: " + "; ".join(problems[:20])) from None
    return cases


def parse_dataset_json(raw: bytes) -> dict:
    """Decode a dataset file into an object; errors carry no byte or text from the file."""
    try:
        parsed = json.loads(raw)
    except ValueError:  # JSONDecodeError and UnicodeDecodeError both quote the input
        raise DatasetValidationError("Dataset is not valid UTF-8 JSON") from None
    if not isinstance(parsed, dict):
        raise DatasetValidationError("Dataset root must be an object")
    return parsed


def load_dataset(path: Path, catalog: Catalog, raw: bytes | None = None) -> tuple[list[Case], str]:
    """Parse the original dataset. Pass ``raw`` to parse exactly the bytes already hash-checked.

    Every error names the case by position only (``case[3]``), never by identifier or value.
    """
    raw = path.read_bytes() if raw is None else raw
    parsed = parse_dataset_json(raw)
    if parsed.get("provenance") != "Original synthetic examples; provisional, not independently validated":
        raise DatasetValidationError("Missing provenance statement")
    cases = validate_cases(parsed.get("cases"))
    if not 60 <= len(cases) <= 80 or len({c.id for c in cases}) != len(cases):
        raise DatasetValidationError("Dataset must have 60-80 unique cases")
    scenarios = {}
    for index, case in enumerate(cases):
        if case.scenario_id in scenarios and scenarios[case.scenario_id] != case.split:
            raise DatasetValidationError(f"case[{index}]: scenario leaks across splits")
        scenarios[case.scenario_id] = case.split
        exp = case.expected
        if exp.primary_category_id not in exp.category_ids or not set(exp.category_ids) <= set(catalog.category_ids):
            raise DatasetValidationError(f"case[{index}]: invalid category annotation")
        if exp.priority not in catalog.priority_ids:
            raise DatasetValidationError(f"case[{index}]: invalid priority annotation")
        if not case.email["subject"] and not case.email["body"] and not case.email["attachment_name"]:
            raise DatasetValidationError(f"case[{index}]: empty email")
    if not {"development", "test"} <= {c.split for c in cases}:
        raise DatasetValidationError("Both splits required")
    return cases, hashlib.sha256(raw).hexdigest()
