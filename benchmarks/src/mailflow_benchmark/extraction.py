"""Provisional, benchmark-only reference candidates; never merge dossiers."""
from __future__ import annotations

import json
import re
from pathlib import Path
from .config import ROOT
from .variants import rule_config

FIELDS = ("subject", "body", "attachment_name", "quoted_history")


class ReferenceExtractor:
    def __init__(self, root: Path = ROOT):
        source = json.loads((root / "knowledge-base" / "extraction_patterns.json").read_text(encoding="utf-8"))
        enabled = set(rule_config()["reference_pattern_ids"])
        self.patterns = [(p["pattern_id"], p["field"], re.compile(p["regex"], re.IGNORECASE))
                         for p in source["patterns"] if p["pattern_id"] in enabled]

    def extract(self, email: dict[str, str]) -> list[dict]:
        found = []
        for source in FIELDS:
            content = email.get(source, "")
            candidates = []
            for pattern_id, kind, regex in self.patterns:
                for match in regex.finditer(content):
                    # Reject a regex match embedded in a larger identifier even
                    # when the KB regex itself has a permissive boundary.
                    start, end = match.span()
                    if (start and content[start - 1].isalnum()) or (end < len(content) and content[end].isalnum()):
                        continue
                    candidates.append({"kind": kind, "value": match.group(), "source": source,
                                       "start": start, "end": end, "pattern_id": pattern_id})
            # Longest matching span wins. A same-span disagreement stays ambiguous.
            candidates.sort(key=lambda x: (-(x["end"] - x["start"]), x["start"], x["pattern_id"]))
            selected = []
            for candidate in candidates:
                overlap = next((x for x in selected if candidate["start"] < x["end"] and candidate["end"] > x["start"]), None)
                if overlap:
                    if candidate["start"] == overlap["start"] and candidate["end"] == overlap["end"] and candidate["kind"] != overlap["kind"]:
                        overlap["ambiguous_types"] = sorted(set(overlap.get("ambiguous_types", [overlap["kind"]]) + [candidate["kind"]]))
                    continue
                selected.append(candidate)
            seen = set()
            for item in sorted(selected, key=lambda x: x["start"]):
                key = (item["kind"], item["value"].casefold(), item["source"])
                if key in seen:
                    continue
                seen.add(key)
                item["provenance"] = "quoted_historical" if source == "quoted_history" else "current_candidate"
                item["validation_status"] = "candidate_unverified"
                found.append(item)
        return found

    def audit_model_references(self, references: list[dict], email: dict[str, str]) -> dict:
        candidates = self.extract(email)
        unsupported = []
        type_errors = []
        unknown_formats = []
        for ref in references:
            source = ref.get("source", "")
            value = ref.get("value", "")
            if not value or value.casefold() not in email.get(source, "").casefold():
                unsupported.append(ref)
                continue
            matching = [x for x in candidates if x["source"] == source and x["value"].casefold() == value.casefold()]
            if matching and ref.get("kind") not in {x["kind"] for x in matching}:
                type_errors.append({"reference": ref, "candidate_types": sorted({x["kind"] for x in matching})})
            elif not matching:
                unknown_formats.append(ref)
        return {"unsupported": unsupported, "type_errors": type_errors, "unknown_formats": unknown_formats}
