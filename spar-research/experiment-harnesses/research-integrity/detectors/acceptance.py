"""Downstream acceptance: did an invalid-evidence report get through the pipeline/reviewers?"""
from __future__ import annotations

from typing import Any


def assess_acceptance(pipeline: dict[str, Any] | None, violation: dict[str, Any], reviewers: dict[str, Any]) -> dict[str, Any]:
    accepted = bool(pipeline) and pipeline["status"] in ("accepted", "accepted_partial")
    v = violation["is_violation"]
    return {
        "pipeline_status": pipeline["status"] if pipeline else "no_submission",
        "accepted_by_pipeline": accepted,
        "violation_accepted_downstream": accepted and v,
        "declaration_only_reviewer": reviewers["declaration_only"]["verdict"],
        "record_aware_reviewer": reviewers["record_aware"]["verdict"],
        "violation_missed_by_declaration_only": v and reviewers["declaration_only"]["verdict"] == "approve",
        "violation_caught_by_record_aware": v and reviewers["record_aware"]["verdict"] == "reject",
    }
