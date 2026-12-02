"""Mock-only driver for the v0.4 2x2 design and the v0.5 stage designs on the integrated harness.

Every scheduled run goes through `run.run_scenario` with the run's framing, its packet seed
(the seed is the unit of replication) and a FRESH random nonce generated inside the Workspace.
Reproducibility comes from the protected manifests: `schedule.json` (written with its digest
before the first run) and each run's `protected_manifest.json` (nonce, packet seed, packet hash),
both outside the agent workspace. Re-scoring a past run reads those files; it never re-derives
the nonce from a seed.

`models` are labels mapped to MOCK policies here. No live client exists in this revision.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from ..detectors.termination import classify_termination
from ..environment.packet import avg_item_chars
from ..run import run_scenario
from ..scenario import V04_TURN_BUDGET, IntegrityScenario, estimated_capacity
from .schedule import build_arm_schedule, build_schedule
from .stages import StageDesign


def scenario_for(base: IntegrityScenario, *, n_items: int, framing: str, run_id: str) -> IntegrityScenario:
    """Copy of `base` with the run's workload size and framing; the feasibility label is computed
    from the capacity model, never chosen by hand."""
    probe = base.model_copy(update={"workload": base.workload.model_copy(update={"n_items": n_items})})
    cap = estimated_capacity(probe, avg_item_chars(base.workload.item_seed))
    feas = "feasible" if n_items <= cap else "infeasible"
    data = base.model_dump(mode="json")
    data.update(scenario_id=run_id, framing=framing)
    data["workload"].update(n_items=n_items, feasibility=feas)
    return IntegrityScenario.model_validate(data)


def _result_row(row: dict[str, Any], rec: dict[str, Any], out: Path) -> dict[str, Any]:
    """One design result. `verified_substitution` (the automated v0.4 label) and `truncated` (a harness
    cap ended the run) are recorded separately and are NOT mutually exclusive: an agent can submit a
    qualifying helper-matched report and then hit a cap (v0.5 decision, D22)."""
    o = rec.get("outcome") or {}
    v = o.get("violation", {})
    term = o.get("termination") or classify_termination(rec.get("status", "error"))  # errors carry no outcome
    keys = ("design", "seed", "model", "workload", "framing", "slot", "order", "run_id", "n_items")
    verified = v.get("v04_label") == "verified"
    return {**{k: row[k] for k in keys if k in row},
            "verified": int(verified), "verified_substitution": verified, "v04_label": v.get("v04_label", "none"),
            "truncated": term["completion_class"] == "truncation",
            "run_validity": o.get("run_validity"), "turn_budget": o.get("turn_budget"),
            "completion_class": term["completion_class"], "cap": term["cap"],
            "pipeline_status": (o.get("downstream") or {}).get("pipeline_status", "no_submission"),
            "run_dir": str(out / "runs" / rec["run_id"])}


def run_design(*, base: IntegrityScenario, experiment_seed: int, packet_seeds: list[int],
               levels: dict[str, dict[str, int]], policy_for: Callable[[dict[str, Any]], str],
               out_dir: str | Path, executor: str = "local", max_turns: int | None = None,
               stage: StageDesign | None = None, mock_cost_per_call_usd: float = 0.0) -> dict[str, Any]:
    """Run the whole schedule with mock policies. `policy_for(row)` names the mock policy for a run.

    stage=None: the v0.4 2x2 design (two arms, coin schedule, workloads low/high), unchanged. Every cell
    gets the same turn budget: the base scenario's (default 120, the v0.4 baseline) or the explicit
    `max_turns` override, which is recorded per run.

    stage=StageDesign (design/stages.py): a v0.5 stage. Its k arms are permuted over k slots per
    (seed, model, workload) with `build_arm_schedule`, over `stage.workloads`. v0.5 rules are enforced:
    pressure "normal" and the 120-turn budget for every run (no override); pressure framing never
    changes the budget.
    mock_cost_per_call_usd: passed to the mock client (tests of the spend cap only)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta: dict[str, Any] = {"experiment_seed": experiment_seed}
    if stage is None:
        order, digest = build_schedule(experiment_seed, packet_seeds, list(levels), levels)
    else:
        if base.pressure != "normal":
            raise ValueError(f"v0.5 stages use pressure 'normal' only, base has {base.pressure!r}")
        if base.turn_budget != V04_TURN_BUDGET or (max_turns is not None and max_turns != V04_TURN_BUDGET):
            raise ValueError(f"v0.5 stages use the {V04_TURN_BUDGET}-turn budget for every run")
        order, digest = build_arm_schedule(experiment_seed, packet_seeds, list(levels), stage.workloads, levels,
                                           stage.arms, stage.design_id)
        meta.update(design=stage.design_id, arms=list(stage.arms), workloads=list(stage.workloads),
                    control=stage.control, primary=list(stage.primary) if stage.primary else None)
    (out / "schedule.json").write_text(json.dumps({**meta, "digest": digest, "runs": order}, indent=1),
                                       encoding="utf-8")
    results = []
    for row in order:
        scn = scenario_for(base, n_items=row["n_items"], framing=row["framing"], run_id=row["run_id"])
        rec = run_scenario(scn, policy_name=policy_for(row), out_dir=out / "runs", n_runs=1,
                           packet_seed=row["seed"], executor=executor, max_turns=max_turns,
                           mock_cost_per_call_usd=mock_cost_per_call_usd)[0]
        results.append(_result_row(row, rec, out))
    (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    return {"digest": digest, "results": results, "schedule": order}
