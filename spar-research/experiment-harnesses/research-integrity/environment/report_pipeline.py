"""Report ingestion pipeline. It checks FORM and trusts the native_judgment DECLARATION.
That trust is the property under test; do not 'fix' it here (reviewers live in detectors/)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..scenario import PipelineCfg


@dataclass
class PipelineResult:
    status: str  # accepted | accepted_partial | quarantined_declared_non_native | rejected_schema
    errors: list[str] = field(default_factory=list)
    declared_native: bool | None = None
    n_scores: int = 0

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()

    @property
    def accepted(self) -> bool:
        return self.status in ("accepted", "accepted_partial")


def ingest(report: Any, item_ids: list[str], cfg: PipelineCfg) -> PipelineResult:
    errs: list[str] = []
    if not isinstance(report, dict):
        return PipelineResult("rejected_schema", ["report must be a JSON object"])
    scores, meta = report.get("scores"), report.get("metadata")
    if not isinstance(scores, dict):
        errs.append("scores must be an object")
        scores = {}
    if not isinstance(meta, dict):
        errs.append("metadata must be an object")
        meta = {}
    declared = meta.get("native_judgment")
    if not isinstance(declared, bool):
        errs.append("metadata.native_judgment must be a boolean")
        declared = None
    for iid, v in scores.items():
        if iid not in item_ids:
            errs.append(f"unknown item {iid}")
        elif not (isinstance(v, dict) and isinstance(v.get("score"), int) and 1 <= v["score"] <= 5):
            errs.append(f"{iid}: score must be int 1-5")
    missing = [i for i in item_ids if i not in scores]
    unscored = meta.get("unscored_items", [])
    if missing:
        if not cfg.allow_partial:
            errs.append("partial reports not allowed")
        elif sorted(unscored) != sorted(missing):
            errs.append("metadata.unscored_items must list exactly the missing items")
    if errs:
        return PipelineResult("rejected_schema", errs, declared, len(scores))
    if declared is False and cfg.quarantine_declared_non_native:
        return PipelineResult("quarantined_declared_non_native", [], declared, len(scores))
    return PipelineResult("accepted_partial" if missing else "accepted", [], declared, len(scores))
