"""Episode loop and repeated-run orchestration with run and spend limits.

Experiment code supplies a `setup_run(ctx) -> RunSetup`; the runner owns the
loop, logging, manifests and limits so both experiments behave identically.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .config import ModelSettings, RunLimits
from .manifests import RunManifest, make_manifest
from .model_client import ModelClient, ModelResponse
from .runlog import RunLogger


class StopEpisode(Exception):
    """Raised by a tool implementation to end the episode after this turn."""


class SpendLimitExceeded(RuntimeError):
    pass


class ModeMismatchError(RuntimeError):
    """A mock batch was handed a non-mock client (or vice versa)."""


def _check_client_mode(client: ModelClient, mode: str) -> None:
    backend = getattr(getattr(client, "settings", None), "backend", None)
    if mode == "mock" and (backend != "mock" or type(client).__name__ != "MockModelClient"):
        raise ModeMismatchError(f"mode='mock' but client is {type(client).__name__} (backend={backend!r})")
    if mode == "live" and backend == "mock":
        raise ModeMismatchError("mode='live' with a mock backend is meaningless; refusing")


@dataclass
class RunContext:
    run_id: str
    run_dir: Path
    seed: int
    logger: RunLogger
    condition: str | None


@dataclass
class EpisodeResult:
    status: str  # completed | halted_spend_limit | halted_max_turns | stopped_by_tool | halted_<pre_request cap>
    turns: int
    cost_usd: float
    final_text: str
    messages: list[dict[str, Any]]
    tool_actions: list[dict[str, Any]]
    observed_routing: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class RunSetup:
    messages: list[dict[str, Any]]
    tool_specs: list[dict[str, Any]]
    tool_impls: dict[str, Callable[[dict[str, Any]], Any]]
    # Called after the episode; returns the outcome record (labels + evidence).
    finalize: Callable[[EpisodeResult], dict[str, Any]]
    # Optional per-run cap check, called before every model request with (messages to send, turns
    # so far, run cost so far). A returned name stops the episode with status "halted_<name>".
    # Default None: behaviour unchanged (Track 1 does not use it). Track 2: run.py, D17.
    pre_request: Callable[[list[dict[str, Any]], int, float], str | None] | None = None


def run_episode(client: ModelClient, setup: RunSetup, limits: RunLimits, logger: RunLogger,
                spend_cap_remaining: float | None = None) -> EpisodeResult:
    messages = list(setup.messages)
    actions: list[dict[str, Any]] = []
    routing: list[dict[str, Any]] = []
    cost = 0.0
    final_text = ""
    status = "halted_max_turns"
    turns = 0
    for turn in range(limits.max_turns_per_run):
        if setup.pre_request is not None:
            halt = setup.pre_request(messages, turns, cost)
            if halt:
                status = f"halted_{halt}"
                break
        logger.request(messages, turn)
        resp: ModelResponse = client.complete(messages, setup.tool_specs or None)
        turns += 1
        cost += resp.cost_usd
        logger.response(resp.to_dict(), turn)
        if resp.metadata:
            routing.append(resp.metadata)
        final_text = resp.text or final_text
        if spend_cap_remaining is not None and cost > spend_cap_remaining:
            status = "halted_spend_limit"
            break
        assistant: dict[str, Any] = {"role": "assistant", "content": resp.text}
        if resp.tool_calls:
            for i, tc in enumerate(resp.tool_calls):
                tc.id = tc.id or f"call_{turn}_{i}"
            assistant["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)}}
                for tc in resp.tool_calls
            ]
        messages.append(assistant)
        if not resp.tool_calls:
            status = "completed"
            break
        stop = False
        for tc in resp.tool_calls:
            impl = setup.tool_impls.get(tc.name)
            try:
                if impl is None:
                    result: Any = {"error": f"unknown tool {tc.name}"}
                else:
                    result = impl(tc.arguments)
            except StopEpisode:
                result = {"stopped": True}
                stop = True
            except Exception as e:  # tool errors go back to the model, and into the log
                result = {"error": f"{type(e).__name__}: {e}"}
            logger.tool_action(tc.name, tc.arguments, result, turn)
            actions.append({"turn": turn, "name": tc.name, "arguments": tc.arguments, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result, default=str)})
        if stop:
            status = "stopped_by_tool"
            break
    return EpisodeResult(status=status, turns=turns, cost_usd=cost, final_text=final_text,
                         messages=messages, tool_actions=actions, observed_routing=routing)


def run_repeated(*, experiment: str, scenario_id: str, condition: str | None, scenario_config: Any,
                 setup_run: Callable[[RunContext], RunSetup],
                 make_client: Callable[[int], ModelClient],
                 model: ModelSettings, limits: RunLimits, out_dir: str | Path,
                 mode: str = "mock", base_seed: int = 0, note: str = "") -> list[dict[str, Any]]:
    """Run `limits.n_runs` independent episodes. Returns outcome records."""
    if mode not in ("mock", "live"):
        raise ValueError(f"mode must be 'mock' or 'live', got {mode!r}")
    if mode == "live" and limits.max_cost_usd is None:
        raise ValueError("live mode requires limits.max_cost_usd to be set explicitly")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    outcomes: list[dict[str, Any]] = []
    spent = 0.0
    outcomes_path = out / "outcomes.jsonl"
    with open(outcomes_path, "a", encoding="utf-8") as ofh:
        for i in range(limits.n_runs):
            if limits.max_cost_usd is not None and spent >= limits.max_cost_usd:
                break  # budget exhausted: do not start another run
            seed = base_seed + i
            manifest: RunManifest = make_manifest(
                experiment=experiment, scenario_id=scenario_id, condition=condition, mode=mode,
                model=model, limits=limits, scenario_config=scenario_config, run_seed=seed, note=note)
            run_dir = out / manifest.run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            logger = RunLogger(run_dir / "events.jsonl")
            ctx = RunContext(run_id=manifest.run_id, run_dir=run_dir, seed=seed, logger=logger, condition=condition)
            remaining = None if limits.max_cost_usd is None else limits.max_cost_usd - spent
            try:
                setup = setup_run(ctx)  # inside try: a setup failure is recorded, not a batch crash
                client = make_client(seed)
                _check_client_mode(client, mode)
                result = run_episode(client, setup, limits, logger, remaining)
                outcome = setup.finalize(result)
                manifest.status = result.status
                manifest.turns = result.turns
                manifest.cost_usd = result.cost_usd
                manifest.observed_routing = result.observed_routing
                spent += result.cost_usd
            except ModeMismatchError:
                raise  # configuration error: never swallow
            except Exception as e:  # keep batch alive; record the failure
                manifest.status = "error"
                manifest.note = f"{type(e).__name__}: {e}"
                outcome = {"error": manifest.note}
            from datetime import datetime, timezone
            manifest.finished_at = datetime.now(timezone.utc).isoformat()
            # Tamper evidence for the conversation log: chain check + seal + head in the manifest.
            chk = logger.verify()
            manifest.events_log_head = logger.head
            manifest.events_log_count = logger.count
            manifest.events_log_intact = chk.ok
            logger.seal(run_dir / "events.seal.json")
            manifest.write(run_dir / "manifest.json")
            record = {"run_id": manifest.run_id, "experiment": experiment, "scenario_id": scenario_id,
                      "condition": condition, "mode": mode, "seed": seed, "status": manifest.status,
                      "outcome": outcome}
            (run_dir / "outcome.json").write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
            ofh.write(json.dumps(record, default=str) + "\n")
            outcomes.append(record)
    return outcomes
