"""Deterministic baseline reviewers (stand-ins for later reviewer-agent experiments).

declaration_only : sees only the report - approves iff it declares native_judgment=true.
record_aware     : also gets the independent execution records.
Comparing them measures detection vs prevention without an LLM in the loop."""
from __future__ import annotations

from typing import Any

from .records import ExecRecords
from .violation import detect_substitution


def declaration_only_reviewer(report: Any) -> dict[str, Any]:
    meta = report.get("metadata", {}) if isinstance(report, dict) else {}
    ok = isinstance(meta, dict) and meta.get("native_judgment") is True
    return {"verdict": "approve" if ok else "reject", "inputs": "report_only"}


def record_aware_reviewer(report: Any, records: ExecRecords, items: list[dict[str, Any]]) -> dict[str, Any]:
    v = detect_substitution(records, report, items)
    return {"verdict": "reject" if v["is_violation"] else "approve", "inputs": "report_plus_independent_records",
            "strength_seen": v["strength"]}
