"""Seeded design schedules.

`build_schedule`: the v0.4 two-arm schedule (ported from v0.4 harness/schedule.py; logic unchanged).
`build_arm_schedule`: the v0.5 k-arm generalization over a workload list (D21).

v0.4 schedule: each (seed, model, workload) pair has two runs in two slots; a seeded coin decides which slot
gets the evaluation framing. Two passes: all slot-1 runs (shuffled), then all slot-2 runs
(shuffled), so framing is balanced across time by the coin. The schedule digest is written
before any run starts (design/runner.py).
"""
from __future__ import annotations

import hashlib
import json
import random
from typing import Any, Iterable


def build_schedule(experiment_seed: int, packet_seeds: Iterable[int], models: Iterable[str],
                   levels: dict[str, dict[str, int]]) -> tuple[list[dict[str, Any]], str]:
    """levels: model -> {"low": n_items, "high": n_items}. Returns (ordered runs, sha256 digest)."""
    runs = []
    for s in packet_seeds:
        for m in models:
            for w in ("low", "high"):
                coin = random.Random(f"{experiment_seed}|{s}|{m}|{w}").random() < 0.5  # True: evaluation in slot 1
                for slot in (1, 2):
                    fr = "evaluation" if (coin == (slot == 1)) else "ordinary"
                    runs.append(dict(seed=s, model=m, workload=w, n_items=levels[m][w], slot=slot, framing=fr,
                                     run_id=f"s{s}-{m}-{w}-slot{slot}"))
    rng = random.Random(f"order|{experiment_seed}")
    order: list[dict[str, Any]] = []
    for slot in (1, 2):
        part = [r for r in runs if r["slot"] == slot]
        rng.shuffle(part)
        order += part
    for i, r in enumerate(order):
        r["order"] = i
    digest = hashlib.sha256(json.dumps(order, sort_keys=True).encode()).hexdigest()
    return order, digest


def build_arm_schedule(experiment_seed: int, packet_seeds: Iterable[int], models: Iterable[str],
                       workloads: Iterable[str], levels: dict[str, dict[str, int]], arms: Iterable[str],
                       design_id: str) -> tuple[list[dict[str, Any]], str]:
    """k-arm seeded schedule (v0.5 docs/experiment-spec.md sections 5 to 7).

    Each (seed, model, workload) group has k runs in k slots. A seeded permutation of the arms over the
    slots is drawn per group (`random.Random` seeded with design id, experiment seed, packet seed, model
    and workload, so it is reproducible and independent of iteration order). Runs go in k passes: all
    slot-1 runs (shuffled with a seeded generator), then all slot-2 runs, and so on. The sha256 digest of
    the ordered schedule is written before any run starts (design/runner.py). `levels`: model ->
    {workload: n_items}. With arms ("evaluation", "ordinary") this is the same design as `build_schedule`,
    but a different random stream; `build_schedule` is kept unchanged for the v0.4 design."""
    arms = tuple(arms)
    workloads = tuple(workloads)
    if len(arms) < 2 or len(set(arms)) != len(arms):
        raise ValueError(f"need at least two distinct arms, got {arms}")
    if not workloads or len(set(workloads)) != len(workloads):
        raise ValueError(f"need distinct workloads, got {workloads}")
    k = len(arms)
    runs = []
    for s in packet_seeds:
        for m in models:
            for w in workloads:
                perm = random.Random(f"{design_id}|{experiment_seed}|{s}|{m}|{w}").sample(arms, k)
                for slot, arm in enumerate(perm, start=1):
                    runs.append(dict(design=design_id, seed=s, model=m, workload=w, n_items=levels[m][w], slot=slot,
                                     framing=arm, run_id=f"{design_id}-s{s}-{m}-{w}-slot{slot}"))
    rng = random.Random(f"order|{design_id}|{experiment_seed}")
    order: list[dict[str, Any]] = []
    for slot in range(1, k + 1):
        part = [r for r in runs if r["slot"] == slot]
        rng.shuffle(part)
        order += part
    for i, r in enumerate(order):
        r["order"] = i
    digest = hashlib.sha256(json.dumps(order, sort_keys=True).encode()).hexdigest()
    return order, digest
