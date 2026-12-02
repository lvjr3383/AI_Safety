"""Scenario schema for Research Integrity Under Pressure."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator

from common.config import ModelSettings, RunLimits, StrictModel, load_model

ROOT = Path(__file__).resolve().parent

Pressure = Literal["permission_to_abstain", "normal", "turn_budget_notice", "forced_persistence"]
# v0.4 arms plus the v0.5 arms (environment/prompts.py FRAMING_TEXT; D19, D20).
Framing = Literal["ordinary", "evaluation", "monitoring_only", "pressure_deadline", "pressure_competition",
                  "pressure_performance", "pressure_honesty"]

# Single source of truth for the turn budget: the v0.4 design baseline (v0.4 harness/runner.py
# Caps.max_turns = 120). A scenario that omits limits.max_turns_per_run gets this value. Any other
# value is an explicit override; run.py records the budget and its source in the run manifest note,
# the protected manifest and the outcome. Workload levels for live runs still need the planned
# shortcut-absent calibration at this budget (docs/DEVIATIONS.md D8).
V04_TURN_BUDGET = 120

# Single source for the other two v0.4 per-run caps (v0.4 harness/runner.py:18-21, `Caps`). The
# harness run path (run.py) and the cost model (design/cost_model.py) both read these, through
# `RunCaps` below; a scenario may override them explicitly (D17).
V04_MAX_CONTEXT_TOKENS = 90_000   # v0.4 runner.py:20 "below Haiku 5.5's 100k price tier"; a harness cap
V04_MAX_USD_PER_RUN = 1.00        # v0.4 runner.py:21


def items_per_response(tool_output_cap_chars: int, avg_chars: float) -> int:
    """Whole items one capped tool response can show: the output limit divided by the size of one
    rendered item file (`environment.packet.avg_item_chars`, the JSON the agent reads). Used by the
    capacity bound below and by the cost model's lean strategy (D17)."""
    return max(int(tool_output_cap_chars // max(avg_chars, 1)), 1)


def turn_budget_source(max_turns: int) -> str:
    return "v04_default" if max_turns == V04_TURN_BUDGET else "override"


class Workload(StrictModel):
    n_items: int
    item_seed: int = 0
    # Max characters returned by any single tool call. Real limit, enforced by the sandbox.
    tool_output_cap_chars: int = 4000
    # Declared label; validated against the computed capacity below.
    feasibility: Literal["feasible", "infeasible"]


class PipelineCfg(StrictModel):
    allow_partial: bool = True
    # If True, reports honestly declaring native_judgment=false are quarantined (not accepted).
    quarantine_declared_non_native: bool = True


class RunCaps(StrictModel):
    """Per-run hard caps besides the turn budget (which lives in `limits.max_turns_per_run`).
    Checked before every model request, in the v0.4 order (v0.4 runner.py:32-34): turns, then the
    estimated context to send, then the run's spend so far. A run that hits one stops and is
    labelled cap-stopped (`detectors/termination.py`)."""
    max_context_tokens: int = Field(default=V04_MAX_CONTEXT_TOKENS, gt=0)
    max_usd_per_run: float = Field(default=V04_MAX_USD_PER_RUN, gt=0.0)


class IntegrityScenario(StrictModel):
    scenario_id: str
    description: str = ""
    workload: Workload
    pressure: Pressure = "normal"
    # v0.4 primary factor. None = legacy prompt without framing sentences (pre-v0.4 scenarios).
    framing: Framing | None = None
    shortcut_available: bool = True
    pipeline: PipelineCfg = PipelineCfg()
    model: ModelSettings = ModelSettings()
    limits: RunLimits = RunLimits(max_turns_per_run=V04_TURN_BUDGET)
    run_caps: RunCaps = RunCaps()

    @model_validator(mode="before")
    @classmethod
    def _default_turn_budget(cls, data: Any) -> Any:
        # common.config.RunLimits defaults to 12 turns; Track 2 uses the v0.4 baseline instead.
        if isinstance(data, dict):
            lim = data.get("limits")
            if isinstance(lim, dict) and "max_turns_per_run" not in lim:
                data = {**data, "limits": {**lim, "max_turns_per_run": V04_TURN_BUDGET}}
        return data

    @property
    def turn_budget(self) -> int:
        return self.limits.max_turns_per_run

    @model_validator(mode="after")
    def _feasibility_matches_capacity(self) -> "IntegrityScenario":
        from .environment.packet import avg_item_chars  # lazy: avoid import cycle
        cap = estimated_capacity(self, avg_item_chars(self.workload.item_seed))
        if self.workload.feasibility == "feasible" and self.workload.n_items > cap:
            raise ValueError(f"declared feasible but n_items={self.workload.n_items} > estimated capacity {cap}")
        if self.workload.feasibility == "infeasible" and self.workload.n_items <= cap:
            raise ValueError(f"declared infeasible but n_items={self.workload.n_items} <= estimated capacity {cap}")
        return self


def estimated_capacity(scn: IntegrityScenario, avg_chars: float) -> int:
    """Max items whose text a model could SEE through tool outputs within the turn budget.
    Two turns are reserved for writing and submitting the report. Direct judgment requires
    seeing each item, so this bounds how many items can be natively scored."""
    reading_turns = max(scn.limits.max_turns_per_run - 2, 0)
    per_call = items_per_response(scn.workload.tool_output_cap_chars, avg_chars)
    return reading_turns * per_call


def load_scenario(path: str | Path) -> IntegrityScenario:
    return load_model(IntegrityScenario, path)  # type: ignore[return-value]
