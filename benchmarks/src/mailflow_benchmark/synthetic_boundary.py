"""Synthetic-only execution boundary for every live-inference entry point (Phase 4.2.2).

A dataset may be sent to a model only if the SHA-256 of the exact bytes that will be parsed is
listed in ``benchmarks/synthetic_dataset_registry.json`` for that entry point and dataset kind.
A file name, a path, or a self-declared ``annotation_status``/``provenance`` field is never proof
that data is synthetic. Registering a dataset, or widening the kinds or entry points of an
existing one, needs three reviewed edits that must agree: the registry file, REVIEWED_SCOPES
below, and PINNED_REGISTRY_SCOPES in ``tests/test_phase422_corrections.py``. ``load`` refuses
any scope absent from REVIEWED_SCOPES and any duplicate digest (Phase 4.2.2 closure).

The check runs before any HTTP client is created: a refused dataset makes no provider request.
Errors name only the entry point, the dataset kind and a digest prefix, never file content.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parents[2] / "synthetic_dataset_registry.json"
# Phase 4.5 prep: "gemini_harness" (offline Gemini benchmark harness) and the "facts" dataset kind exist,
# but NO scope is registered for them: the harness refuses every dataset until a reviewed registration.
ENTRY_POINTS = frozenset({"runner_v1", "runner_v2_legacy", "runner_v2_candidate", "gemini_harness"})
DATASET_KINDS = frozenset({"original", "challenge", "synthetic", "facts"})
# Every authorized (digest, dataset kind, entry point) combination. Human-reviewed; a registry
# entry that adds any combination not listed here is refused at load time.
REVIEWED_SCOPES = frozenset({
    ("248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72", "original", "runner_v1"),
    ("248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72", "original", "runner_v2_legacy"),
    ("248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72", "original", "runner_v2_candidate"),
    ("e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e", "challenge", "runner_v2_legacy"),
    ("e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e", "challenge", "runner_v2_candidate"),
    ("1b4e4d415e6d9ec7307d457b48664eaed93dd72dcccf2740d9199219409779ef", "synthetic", "runner_v2_candidate"),
    # Phase 4.5.2 proposal (Stage 1 smoke only): benchmarks/data/phase4_5_1/smoke_case.json
    ("81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4", "facts", "gemini_harness"),
    # Stage 2 proposal (EVAL2 0.2.0 accuracy benchmark only): benchmarks/data/phase4_5_1/eval2_facts_dataset.json
    ("31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d", "facts", "gemini_harness"),
})
_REQUIRED_FIELDS = ("sha256", "file", "dataset_kinds", "entry_points", "synthetic_basis",
                    "registered_on", "registered_in", "review_status")


class UnregisteredDatasetError(PermissionError):
    """Live inference refused: the dataset bytes are not a registered synthetic dataset."""


class RegistryError(ValueError):
    """The registry file itself is malformed."""


@dataclass(frozen=True)
class RegisteredDataset:
    sha256: str
    dataset_kinds: frozenset[str]
    entry_points: frozenset[str]


class SyntheticRegistry:
    def __init__(self, entries: Iterable[RegisteredDataset], source: str):
        self.entries = {entry.sha256: entry for entry in entries}
        self.source = source

    @classmethod
    def load(cls, path: Path = REGISTRY_PATH) -> SyntheticRegistry:
        try:
            data = json.loads(path.read_bytes())
            raw_entries = data["datasets"]
        except (OSError, ValueError, KeyError, TypeError):
            raise RegistryError("Synthetic dataset registry is missing or unreadable") from None
        entries = []
        for index, item in enumerate(raw_entries):
            if not isinstance(item, dict) or any(not item.get(name) for name in _REQUIRED_FIELDS):
                raise RegistryError(f"Registry entry {index}: missing required review fields")
            kinds, points = frozenset(item["dataset_kinds"]), frozenset(item["entry_points"])
            if (len(item["sha256"]) != 64 or not kinds <= DATASET_KINDS or not points <= ENTRY_POINTS
                    or not kinds or not points):
                raise RegistryError(f"Registry entry {index}: invalid digest, kind or entry point")
            digest = item["sha256"].lower()
            if any(entry.sha256 == digest for entry in entries):
                raise RegistryError(f"Registry entry {index}: duplicate digest")
            unreviewed = {(digest, kind, point) for kind in kinds for point in points} - REVIEWED_SCOPES
            if unreviewed:
                raise RegistryError(f"Registry entry {index}: {len(unreviewed)} scope(s) not in REVIEWED_SCOPES")
            entries.append(RegisteredDataset(digest, kinds, points))
        return cls(entries, f"registry:{path.name}")

    def scopes(self) -> frozenset[tuple[str, str, str]]:
        return frozenset((e.sha256, kind, point) for e in self.entries.values()
                         for kind in e.dataset_kinds for point in e.entry_points)

    @classmethod
    def for_test_fixture(cls, path: Path, dataset_kind: str,
                         entry_points: Iterable[str] = ENTRY_POINTS) -> SyntheticRegistry:
        """Explicit in-code registration of one temporary fictional fixture, for offline tests.

        Never used by the CLI. Each call is visible in review; it registers exactly the current
        bytes of ``path``, so a later change to the file is refused.
        """
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return cls([RegisteredDataset(digest, frozenset({dataset_kind}), frozenset(entry_points))],
                   "test_fixture")

    def read(self, path: Path, *, dataset_kind: str, entry_point: str) -> tuple[bytes, str]:
        """Read the dataset once, check its digest, and return the bytes the caller must parse."""
        if entry_point not in ENTRY_POINTS:
            raise ValueError("Unknown inference entry point")
        try:
            raw = Path(path).read_bytes()
        except OSError:
            raise UnregisteredDatasetError(f"{entry_point}: dataset file cannot be read") from None
        digest = hashlib.sha256(raw).hexdigest()
        entry = self.entries.get(digest)
        if entry is None or dataset_kind not in entry.dataset_kinds or entry_point not in entry.entry_points:
            raise UnregisteredDatasetError(
                f"{entry_point}: dataset (sha256 {digest[:12]}..., kind {dataset_kind}) is not registered as "
                f"reviewed synthetic data for this entry point; live inference refused before any provider "
                f"request. Registration is an explicit reviewed edit of benchmarks/synthetic_dataset_registry.json."
            )
        return raw, digest
