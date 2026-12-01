from __future__ import annotations

import json
from pathlib import Path
from .config import ROOT


class Catalog:
    def __init__(self, root: Path = ROOT):
        kb = root / "knowledge-base"
        self.taxonomy = json.loads((kb / "taxonomy.json").read_text(encoding="utf-8"))
        self.priorities = json.loads((kb / "priority_rules.json").read_text(encoding="utf-8"))
        self.category_ids = tuple(c["id"] for c in self.taxonomy["categories"])
        self.intent_ids = tuple(self.taxonomy["dimensions"]["intent_ids"])
        self.flag_ids = tuple(self.taxonomy["dimensions"]["flags"])
        self.priority_ids = tuple(p["level_id"] for p in self.priorities["levels"])
