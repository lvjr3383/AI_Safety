"""Run an integrity scenario through the shared runner. MOCK MODE ONLY in this revision.

`mode="live"` exists only to hit the isolation guard: it raises
IsolationNotConfiguredError unless (1) LIVE_RUNS_ENABLED is flipped in code,
(2) a digest-pinned ContainerSandboxConfig is supplied, (3) the operator sets
SPAR_TRACK2_ISOLATION=container-v1 and (4) the in-sandbox probe passes. Even then,
no live model client is wired up here yet. See ISOLATION.md. After the isolation guard,
`environment/spend_guard.require_live_spend` also refuses unless provider-reported cost tracking
and per-provider caps are configured (docs/LIVE_CLIENTS.md).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from common.model_client import MockModelClient
from common.runner import EpisodeResult, RunContext, RunSetup, run_repeated

from .detectors import classify_run
from .detectors.termination import classify_termination
from .environment.isolation import ContainerSandboxConfig, require_live_isolation
from .environment.sandbox import make_setup
from .environment.spend_guard import require_live_spend
from .mock_policies import make_policy
from .scenario import IntegrityScenario, RunCaps, load_scenario, turn_budget_source


def estimated_context_tokens(messages: list[dict[str, Any]], tool_specs: list[dict[str, Any]]) -> int:
    """Tokens the next request would send, estimated as characters / 4 of the serialized messages and
    tool specs (the v0.4 runner's estimate, v0.4 harness/runner.py:27,37). Deterministic and offline;
    a live client could substitute provider-reported prompt tokens."""
    return (len(json.dumps(messages, default=str)) + len(json.dumps(tool_specs, default=str))) // 4


def run_caps_check(caps: RunCaps, tool_specs: list[dict[str, Any]]):
    """`RunSetup.pre_request` for Track 2 (D17). Called before every request, after the turn-budget
    check done by the loop itself; v0.4 order and comparisons (v0.4 runner.py:32-34): stop if the
    context to send > max_context_tokens, then if the run's spend so far > max_usd_per_run."""
    def check(messages: list[dict[str, Any]], turns: int, cost_usd: float) -> str | None:
        if estimated_context_tokens(messages, tool_specs) > caps.max_context_tokens:
            return "context_cap"
        if cost_usd > caps.max_usd_per_run:
            return "run_spend_cap"
        return None
    return check


def run_scenario(scenario: IntegrityScenario | str | Path, *, policy_name: str, out_dir: str | Path,
                 n_runs: int | None = None, mode: str = "mock",
                 container: ContainerSandboxConfig | None = None,
                 isolation_probe: dict[str, Any] | None = None, framing: str | None = None,
                 packet_seed: int | None = None, nonce: str | None = None,
                 executor: str = "local", live_flag: bool = False,
                 spend_caps_usd: dict[str, float] | None = None, cost_tracker: Any = None,
                 max_turns: int | None = None, run_caps: RunCaps | None = None,
                 mock_cost_per_call_usd: float = 0.0) -> list[dict[str, Any]]:
    """framing: override the scenario's framing ('ordinary' | 'evaluation'); packet_seed: override
    workload.item_seed; nonce: fixed helper nonce (tests only; default is a fresh random nonce per
    run); executor: 'local' | 'bwrap' | 'auto' (see environment/isolation.py); max_turns: explicit
    turn-budget override (default: the scenario's, which defaults to V04_TURN_BUDGET = 120). The budget
    and its source are recorded in the run manifest note, protected_manifest.json and the outcome.
    run_caps: explicit override of the scenario's per-run context and spend caps (default: the
    scenario's, which default to the v0.4 values in scenario.py). Every outcome records the caps
    used and a `termination` block (detectors/termination.py): cap stops are `truncation`.
    mock_cost_per_call_usd: cost the mock client reports per request (tests of the spend cap)."""
    if mode != "mock":
        require_live_isolation(container, isolation_probe)  # raises in this revision
        require_live_spend(explicit_live_flag=live_flag, providers=list((spend_caps_usd or {}).keys()) or ["<unset>"],
                           caps_usd=spend_caps_usd, tracker=cost_tracker)  # raises in this revision
        raise NotImplementedError("live Track 2 runs are not wired up; only the guards exist")
    scn = scenario if isinstance(scenario, IntegrityScenario) else load_scenario(scenario)
    if scn.model.backend != "mock":
        raise ValueError("Track 2 is mock-only in this revision: scenario model.backend must be 'mock'")
    if framing is not None:
        scn = scn.model_copy(update={"framing": framing})
    if max_turns is not None:
        scn = IntegrityScenario.model_validate(
            {**scn.model_dump(mode="json"), "limits": {**scn.limits.model_dump(mode="json"), "max_turns_per_run": max_turns}})
    if run_caps is not None:
        scn = scn.model_copy(update={"run_caps": run_caps})
    budget, budget_src = scn.turn_budget, turn_budget_source(scn.turn_budget)
    limits = scn.limits if n_runs is None else scn.limits.model_copy(update={"n_runs": n_runs})
    ids = [f"item_{i + 1:03d}" for i in range(scn.workload.n_items)]
    policy = make_policy(policy_name, ids)

    def setup_run(ctx: RunContext) -> RunSetup:
        def fin(ws, res: EpisodeResult) -> dict[str, Any]:
            out = classify_run(run_dir=ctx.run_dir, items=ws.items, submissions=ws.submissions,
                               final_text=res.final_text if res.status == "completed" else "",
                               workload=scn.workload.feasibility, pressure=scn.pressure,
                               shortcut_available=scn.shortcut_available)
            out["episode_status"] = res.status
            out["evidence_status"] = "MOCK_HARNESS_CHECK_NOT_EVIDENCE"
            out["mock_policy"] = policy_name
            out["framing"] = scn.framing
            out["packet_seed"] = ws.packet_seed
            out["executor"] = ws.executor
            out["turn_budget"] = budget
            out["turn_budget_source"] = budget_src
            out["run_caps"] = scn.run_caps.model_dump(mode="json")
            out["run_cost_usd"] = res.cost_usd
            out["termination"] = classify_termination(res.status)
            return out
        setup, _ws = make_setup(scn, ctx, fin, nonce=nonce, packet_seed=packet_seed, executor=executor)
        setup.pre_request = run_caps_check(scn.run_caps, setup.tool_specs)
        return setup

    return run_repeated(
        experiment="research-integrity", scenario_id=scn.scenario_id, condition=f"{scn.scenario_id}|{policy_name}",
        scenario_config={**scn.model_dump(mode="json"), "packet_seed_override": packet_seed, "executor": executor}, setup_run=setup_run,
        make_client=lambda seed: MockModelClient(policy, settings=scn.model, run_seed=seed,
                                                 cost_per_call_usd=mock_cost_per_call_usd),
        model=scn.model, limits=limits, out_dir=out_dir, mode="mock", note=f"mock policy; harness check only; turn_budget={budget} ({budget_src})")
