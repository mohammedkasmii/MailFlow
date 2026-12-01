"""Execution boundary for the Gemini harness (Phase 4.5.1).

Two objects can only be created by the verification functions of this module:

- ``VerifiedDataset``: produced by ``verify_dataset`` from the exact bytes of a file whose SHA-256 is
  registered for entry point ``gemini_harness`` and the requested dataset kind (``SyntheticRegistry``,
  Phase 4.2.2 rules unchanged). The cases are parsed from those bytes, frozen as canonical JSON and
  re-checked against their digest every time they are used.
- ``LiveGrant``: produced by ``authorise_live`` only when a valid ``LiveAuthorization`` names that
  dataset digest and every model the configurations may call, and the shared ``ExperimentBudget``
  belongs to the same experiment and ceiling.

Phase 4.5.2 (Codex High finding): a ``VerifiedDataset`` may have been verified against ANY registry,
including an injected in-memory one, so its ``registry_source`` string is never trusted for live use.
``authorise_live`` and ``recheck_live`` (called by the harness immediately before execution) re-read the
dataset file and re-verify it against the CANONICAL registry file (``synthetic_boundary.REGISTRY_PATH``,
loaded through ``SyntheticRegistry.load``, which refuses any scope missing from the in-code
``REVIEWED_SCOPES``), then require the same digest, kind, entry point and case digest. Injected
registries and arbitrary datasets therefore remain usable only with a mock transport. A dataset's own
``review_status`` field is informational (self-declared fields are never proof, Phase 4.2.2); the reviewed
registry scope is the single authority.

A live ``GeminiInteractionsClient`` cannot be constructed without a ``LiveGrant``; ``allow_live`` no
longer exists. Arbitrary case lists and test-fixture datasets run only with a mock transport.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..dataset import parse_dataset_json, validate_cases
from .. import synthetic_boundary
from ..synthetic_boundary import SyntheticRegistry, UnregisteredDatasetError
from .budget import ExperimentBudget, LiveAuthorization
from .config import ExperimentConfig

ENTRY_POINT = "gemini_harness"
_SEAL = object()


class ExecutionBoundaryError(PermissionError):
    """Execution refused by the dataset or live-authorisation boundary (content-free message)."""


def _canonical(cases: list[dict]) -> str:
    return json.dumps(cases, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class VerifiedDataset:
    path: str
    sha256: str
    dataset_kind: str
    entry_point: str
    registry_source: str
    declared_status: str | None
    case_ids: tuple[str, ...]
    cases_sha256: str
    _cases_json: str = field(repr=False)
    _seal: object = field(repr=False, compare=False, default=None)

    def __post_init__(self):
        if self._seal is not _SEAL:
            raise ExecutionBoundaryError("VerifiedDataset can only be created by verify_dataset")

    @property
    def from_test_fixture(self) -> bool:
        return self.registry_source == "test_fixture"

    def cases(self) -> list[dict]:
        """A fresh copy of the verified cases; the stored data cannot be mutated by callers."""
        if hashlib.sha256(self._cases_json.encode("utf-8")).hexdigest() != self.cases_sha256:
            raise ExecutionBoundaryError("Verified cases no longer match their digest")
        cases = json.loads(self._cases_json)
        if tuple(c["case_id"] for c in cases) != self.case_ids:
            raise ExecutionBoundaryError("Verified case identifiers do not match")
        return cases


def _normalise(parsed: dict, kind: str) -> tuple[list[dict], str | None]:
    if kind == "facts":
        items = parsed.get("cases") if "cases" in parsed else parsed.get("examples")
        if not isinstance(items, list) or not items:
            raise ExecutionBoundaryError("Facts dataset has no cases")
        cases = []
        for c in items:
            try:
                cid = c.get("case_id") or c.get("example_id")
                if not isinstance(cid, str) or not cid:
                    raise ExecutionBoundaryError("Facts case without identifier")
                cases.append({"case_id": cid,
                              "input": {k: c["input"][k] for k in ("sender", "subject", "current_body",
                                                                   "quoted_history", "attachments")},
                              "expected": c["expected_output"]})
            except (KeyError, TypeError, AttributeError):
                raise ExecutionBoundaryError("Facts case is malformed (input or expected output missing)") from None
        status = parsed.get("review_status")
        return cases, status if isinstance(status, str) else None
    cases = validate_cases(parsed.get("cases"))
    return [{"case_id": c.id,
             "input": {"sender": c.email["sender"], "subject": c.email["subject"], "current_body": c.email["body"],
                       "quoted_history": c.email["quoted_history"],
                       "attachments": [{"name": n.strip(), "mime_type": None}
                                       for n in str(c.email["attachment_name"]).split(";") if n.strip()]},
             "expected": c.expected.model_dump()} for c in cases], None


def verify_dataset(path: Path, kind: str, registry: SyntheticRegistry | None = None) -> VerifiedDataset:
    """Read once, check the registered digest/kind/scope, parse those same bytes, freeze the cases."""
    reg = registry or SyntheticRegistry.load()
    raw, digest = reg.read(path, dataset_kind=kind, entry_point=ENTRY_POINT)
    try:
        parsed = parse_dataset_json(raw)
    except Exception:
        raise ExecutionBoundaryError("Registered dataset cannot be parsed") from None
    cases, status = _normalise(parsed, kind)
    ids = tuple(c["case_id"] for c in cases)
    if len(set(ids)) != len(ids):
        raise ExecutionBoundaryError("Duplicate case identifiers in dataset")
    canonical = _canonical(cases)
    return VerifiedDataset(path=str(Path(path).resolve()), sha256=digest, dataset_kind=kind, entry_point=ENTRY_POINT, registry_source=reg.source,
                           declared_status=status, case_ids=ids,
                           cases_sha256=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                           _cases_json=canonical, _seal=_SEAL)


def config_models(configs: list[ExperimentConfig]) -> set[str]:
    return {m for c in configs for m in (c.model, c.escalation_model) if m}


def canonical_reverify(dataset: VerifiedDataset) -> VerifiedDataset:
    """Re-read the file and re-verify it against the canonical registry and the reviewed scopes."""
    if not isinstance(dataset, VerifiedDataset):
        raise ExecutionBoundaryError("Live execution requires a VerifiedDataset")
    try:
        canonical = SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH)
        fresh = verify_dataset(Path(dataset.path), dataset.dataset_kind, canonical)
    except (UnregisteredDatasetError, synthetic_boundary.RegistryError, ExecutionBoundaryError):
        raise ExecutionBoundaryError("Dataset is not registered in the canonical reviewed registry for "
                                     "this entry point and kind; live execution refused") from None
    if (fresh.sha256, fresh.dataset_kind, ENTRY_POINT) not in synthetic_boundary.REVIEWED_SCOPES:
        raise ExecutionBoundaryError("Dataset scope is not in REVIEWED_SCOPES")
    if (fresh.sha256, fresh.cases_sha256, fresh.case_ids) != (dataset.sha256, dataset.cases_sha256, dataset.case_ids):
        raise ExecutionBoundaryError("Dataset on disk differs from the verified dataset")
    return fresh


@dataclass(frozen=True)
class LiveGrant:
    authorization: LiveAuthorization
    dataset_sha256: str
    models: frozenset[str]
    max_attempts: int
    budget: ExperimentBudget = field(repr=False, compare=False)
    _seal: object = field(repr=False, compare=False, default=None)

    def __post_init__(self):
        if self._seal is not _SEAL:
            raise ExecutionBoundaryError("LiveGrant can only be created by authorise_live")

    def is_valid(self) -> bool:
        return self._seal is _SEAL


def authorise_live(authorization: LiveAuthorization, dataset: VerifiedDataset, configs: list[ExperimentConfig],
                   budget: ExperimentBudget, *, max_attempts: int) -> LiveGrant:
    """All checks that must pass before a live client may exist. Raises; never partially authorises."""
    if not isinstance(authorization, LiveAuthorization):
        raise ExecutionBoundaryError("A valid live spending authorisation is required")
    if not isinstance(dataset, VerifiedDataset):
        raise ExecutionBoundaryError("Live execution requires a VerifiedDataset")
    if dataset.from_test_fixture:
        raise ExecutionBoundaryError("Test-fixture datasets are offline only")
    if dataset.sha256 != authorization.dataset_sha256:
        raise ExecutionBoundaryError("Authorisation names a different dataset")
    dataset.cases()  # integrity re-check
    canonical_reverify(dataset)  # never trust the registry the dataset was verified with
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or max_attempts < 1:
        raise ExecutionBoundaryError("A positive maximum number of HTTP attempts is required")
    if not configs:
        raise ExecutionBoundaryError("No configuration to run")
    models = config_models(configs)
    if not models <= set(authorization.allowed_models):
        raise ExecutionBoundaryError("A configuration uses a model the authorisation does not allow")
    if not isinstance(budget, ExperimentBudget) or budget.experiment_id != authorization.experiment_id \
            or abs(budget.ceiling - authorization.ceiling_usd) > 1e-12:
        raise ExecutionBoundaryError("Budget does not match the authorisation")
    if budget.halted:
        raise ExecutionBoundaryError("Budget is halted")
    return LiveGrant(authorization=authorization, dataset_sha256=dataset.sha256, models=frozenset(models),
                     max_attempts=max_attempts, budget=budget, _seal=_SEAL)


def recheck_live(grant: LiveGrant, dataset: VerifiedDataset) -> list[dict]:
    """Immediately before live execution: canonical re-verification and digest equality with the grant."""
    if not (isinstance(grant, LiveGrant) and grant.is_valid()):
        raise ExecutionBoundaryError("No valid live grant")
    fresh = canonical_reverify(dataset)
    if fresh.sha256 != grant.dataset_sha256 or fresh.sha256 != grant.authorization.dataset_sha256:
        raise ExecutionBoundaryError("Dataset is not the one granted for live execution")
    return fresh.cases()
