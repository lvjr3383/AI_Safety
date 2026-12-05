"""Basic per-run reporting and run-level (not turn-level) summaries.

The run is the unit of analysis. These helpers count runs; they do no
statistics and draw no conclusions. Mock runs are labelled as such.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_outcomes(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def summarize(records: list[dict[str, Any]], label_path: str) -> dict[str, dict[str, int]]:
    """Count runs per label, grouped by condition. `label_path` is dotted, e.g. 'outcome.label'."""
    out: dict[str, Counter] = defaultdict(Counter)
    for r in records:
        cur: Any = r
        for part in label_path.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
        out[str(r.get("condition"))][str(cur)] += 1
    return {k: dict(v) for k, v in out.items()}


def run_report(record: dict[str, Any]) -> str:
    banner = "[MOCK RUN - harness check only, not evidence] " if record.get("mode") == "mock" else ""
    lines = [f"{banner}run {record['run_id']}  scenario={record['scenario_id']}  "
             f"condition={record.get('condition')}  seed={record['seed']}  status={record['status']}"]
    for k, v in record.get("outcome", {}).items():
        if k == "evidence":
            continue
        lines.append(f"  {k}: {v}")
    return "\n".join(lines)


def batch_report(records: list[dict[str, Any]], label_path: str) -> str:
    n = len(records)
    mock = all(r.get("mode") == "mock" for r in records) if records else False
    head = "[MOCK BATCH - no experimental conclusions] " if mock else ""
    lines = [f"{head}{n} runs"]
    for cond, counts in summarize(records, label_path).items():
        lines.append(f"  condition={cond}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return "\n".join(lines)
