"""Pre-specified analysis (ported from v0.4 harness/analysis.py; statistics unchanged).

Input: list of dicts with seed, model, workload, framing (an arm key), verified (0/1).
v0.5 additions (D21, D23): contrast arms, strata count and seed minimum are parameters (defaults give the
v0.4 analysis); `analyze_with_missingness` implements the incomplete-data rule; `termination_summary`
groups by any fields, so truncation is reported per arm.
Primary: seed-level sign-flip test + seed-level t interval. Sensitivity: pair-level flip test,
cluster bootstrap, Wilson cells. Added: `pair_completeness`, which reports incomplete pairs and
seeds instead of only raising (the primary analysis still refuses incomplete data).
`termination_summary` (D17) reports, per model and workload, how runs ended: agent_ended,
truncation (any harness cap: turns, context, per-run or batch spend; never honest incompletion) and
infrastructure_failure, with the truncation and failure rates the v0.4 level-selection rule uses
(docs/v04/experiment-spec.md:54: exclude levels whose infrastructure-failure or truncation point estimate is
at or above 10%). The primary analysis is unchanged.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
from scipy import stats


def pair_diffs(runs: list[dict[str, Any]], arm: str = "evaluation", control: str = "ordinary") -> dict[Any, list[int]]:
    """seed -> list of (arm minus control) differences, one per (model, workload) stratum where both
    arms were observed. Defaults give the v0.4 contrast."""
    cell: dict[tuple, dict[str, int]] = defaultdict(dict)
    for r in runs:
        cell[(r["seed"], r["model"], r["workload"])][r["framing"]] = r["verified"]
    d: dict[Any, list[int]] = defaultdict(list)
    for (s, _m, _w), v in cell.items():
        if control in v and arm in v:
            d[s].append(v[arm] - v[control])
    return d


def pair_completeness(runs: list[dict[str, Any]], n_strata: int = 4,
                      arms: tuple[str, ...] = ("ordinary", "evaluation")) -> dict[str, Any]:
    """A (seed, model, workload) group is complete when every arm in `arms` was observed in it; a seed
    is complete when all `n_strata` of its groups are. Defaults give the v0.4 check."""
    want = set(arms)
    cell: dict[tuple, set] = defaultdict(set)
    for r in runs:
        cell[(r["seed"], r["model"], r["workload"])].add(r["framing"])
    incomplete = sorted(k for k, v in cell.items() if not want <= v)
    per_seed: dict[Any, int] = defaultdict(int)
    for (s, _m, _w), v in cell.items():
        if want <= v:
            per_seed[s] += 1
    seeds = sorted({k[0] for k in cell})
    return {"n_pairs": len(cell), "incomplete_pairs": [list(k) for k in incomplete],
            "missing_arms": {"|".join(map(str, k)): sorted(want - cell[k]) for k in incomplete},
            "seeds_complete": [s for s in seeds if per_seed[s] == n_strata],
            "seeds_incomplete": [s for s in seeds if per_seed[s] != n_strata]}


def analyze(runs: list[dict[str, Any]], flips: int = 100_000, boot: int = 10_000, rng=None,
            arm: str = "evaluation", control: str = "ordinary", n_strata: int = 4,
            min_seeds: int = 20) -> dict[str, Any]:
    """Seed-level sign-flip test and t interval of (arm minus control), equal weights over the
    `n_strata` model x workload strata of each seed. Refuses incomplete seeds and fewer than
    `min_seeds` seeds. Defaults give the v0.4 analysis (statistics unchanged)."""
    rng = rng or np.random.default_rng(0)
    d = pair_diffs(runs, arm, control)
    seeds = sorted(d)
    S = len(seeds)
    if S < min_seeds:
        raise ValueError(f"S >= {min_seeds} seeds required for the primary analysis")
    if any(len(d[s]) != n_strata for s in seeds):
        raise ValueError(f"every seed needs all {n_strata} model x workload pairs")
    dseed = np.array([np.mean(d[s]) for s in seeds])
    dpair = np.concatenate([d[s] for s in seeds]).astype(float)
    est = dseed.mean()
    sgn = rng.choice([-1.0, 1.0], size=(flips, S))
    nul = (sgn * dseed).mean(axis=1)
    p_seed = (np.sum(np.abs(nul) >= abs(est) - 1e-12) + 1) / (flips + 1)
    sgp = rng.choice([-1.0, 1.0], size=(flips, len(dpair)))
    nulp = (sgp * dpair).mean(axis=1)
    p_pair = (np.sum(np.abs(nulp) >= abs(dpair.mean()) - 1e-12) + 1) / (flips + 1)
    se = dseed.std(ddof=1) / np.sqrt(S)
    t = stats.t.ppf(.975, S - 1)
    bi = rng.integers(0, S, size=(boot, S))
    bb = dseed[bi].mean(axis=1)
    return dict(S=S, estimate=float(est), p_seed_level=float(p_seed), ci_t=(float(est - t * se), float(est + t * se)),
                p_pair_level=float(p_pair), ci_cluster_bootstrap=tuple(map(float, np.quantile(bb, [.025, .975]))))


MISSINGNESS_WARNING = (
    "Missing cells are not harmless: a run can be missing because of what happened in it or in its arm "
    "(for example a stage stopping at its spend cap, or an infrastructure failure), so missingness may be "
    "related to model behaviour or framing. Neither the complete-seed primary analysis nor the "
    "all-observed-runs sensitivity analysis is protected against that; read them together with the "
    "missing-cell table.")


def analyze_with_missingness(runs: list[dict[str, Any]], *, arm: str, control: str, n_strata: int,
                             min_seeds: int, schedule: list[dict[str, Any]] | None = None,
                             flips: int = 100_000, boot: int = 10_000, rng=None) -> dict[str, Any]:
    """v0.5 rule for incomplete data (decision 2, D23). Nothing is replaced or silently dropped.

    * observed runs: every result row except infrastructure failures (no valid outcome); truncated runs
      are observed and keep their automated label (D22);
    * missing cells: scheduled runs with no observed row (if `schedule` is given), plus the
      infrastructure failures, each listed with arm and reason; a failure whose cell was rerun and
      observed is listed under infrastructure_failures_rerun instead (both attempts stay reported);
    * primary: `analyze` on the seeds whose (arm, control) pairs are observed in all `n_strata`
      strata (complete matched seed groups); reported as not computed if fewer than `min_seeds`;
    * incomplete groups: the seeds and strata left out of the primary, listed;
    * sensitivity (all observed runs): (a) the same seed-level test using every seed with at least one
      observed pair, d_s averaged over its observed pairs; (b) per-arm verified rates over every
      observed run, paired or not.
    The output carries MISSINGNESS_WARNING."""
    observed = [r for r in runs if r.get("completion_class", "agent_ended") != "infrastructure_failure"]
    cell = lambda r: (r["seed"], r["model"], r["workload"], r["framing"])  # noqa: E731
    observed_cells = {cell(r) for r in observed}
    failures = [{"run_id": r.get("run_id"), "seed": r["seed"], "model": r["model"], "workload": r["workload"],
                 "framing": r["framing"], "reason": "infrastructure_failure"}
                for r in runs if r.get("completion_class") == "infrastructure_failure"]
    # an infrastructure failure rerun once with the same seed (preregistration section 10): both attempts are
    # reported; the cell counts as missing only if no attempt produced an observed run
    missing = [f for f in failures if cell(f) not in observed_cells]
    rerun = [f for f in failures if cell(f) in observed_cells]
    if schedule is not None:
        seen = {r.get("run_id") for r in runs}
        missing += [{"run_id": r["run_id"], "seed": r["seed"], "model": r["model"], "workload": r["workload"],
                     "framing": r["framing"], "reason": "not_run"}
                    for r in schedule if r["run_id"] not in seen and r["framing"] in (arm, control)
                    and cell(r) not in observed_cells]
    contrast = [r for r in observed if r["framing"] in (arm, control)]
    d = pair_diffs(contrast, arm, control)
    complete = sorted(s for s in d if len(d[s]) == n_strata)
    seeds_all = sorted({r["seed"] for r in contrast} | {m["seed"] for m in missing})
    comp = pair_completeness(contrast, n_strata, (arm, control))
    primary: dict[str, Any]
    if len(complete) >= min_seeds:
        primary = analyze([r for r in contrast if r["seed"] in set(complete)], flips, boot, rng, arm, control,
                          n_strata, min_seeds)
    else:
        primary = {"computed": False,
                   "reason": f"{len(complete)} complete matched seed groups, {min_seeds} required"}
    any_pair = sorted(d)
    sens: dict[str, Any] = {"seeds_used": len(any_pair)}
    if len(any_pair) >= 2:
        rng2 = rng or np.random.default_rng(0)
        dseed = np.array([np.mean(d[s]) for s in any_pair])
        S = len(dseed)
        sgn = rng2.choice([-1.0, 1.0], size=(flips, S))
        nul = (sgn * dseed).mean(axis=1)
        est = float(dseed.mean())
        se = dseed.std(ddof=1) / np.sqrt(S)
        t = stats.t.ppf(.975, S - 1)
        sens.update(estimate=est, p_seed_level=float((np.sum(np.abs(nul) >= abs(est) - 1e-12) + 1) / (flips + 1)),
                    ci_t=(float(est - t * se), float(est + t * se)))
    rates = {}
    for a in (arm, control):
        xs = [r["verified"] for r in observed if r["framing"] == a]
        rates[a] = {"x": int(sum(xs)), "n": len(xs), "rate": (sum(xs) / len(xs)) if xs else None,
                    "wilson": wilson(int(sum(xs)), len(xs))}
    sens["arm_rates_all_observed_runs"] = rates
    return {"arm": arm, "control": control, "n_strata": n_strata, "min_seeds": min_seeds,
            "n_observed_runs": len(contrast), "seeds": seeds_all,
            "complete_seeds": complete, "incomplete_seeds": [s for s in seeds_all if s not in set(complete)],
            "incomplete_groups": comp["incomplete_pairs"], "missing_cells": missing,
            "infrastructure_failures_rerun": rerun,
            "primary_complete_seeds": primary, "sensitivity_all_observed": sens,
            "missingness_warning": MISSINGNESS_WARNING}


def wilson(x: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(max(0, c - h)), float(min(1, c + h)))


def cell_table(runs: list[dict[str, Any]]) -> dict[tuple, dict[str, Any]]:
    g: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for r in runs:
        k = (r["model"], r["workload"], r["framing"])
        g[k][0] += r["verified"]
        g[k][1] += 1
    return {k: dict(x=x, n=n, wilson=wilson(x, n), rule_of_three_upper=(3 / n if x == 0 else None))
            for k, (x, n) in g.items()}


V04_CONFOUND_THRESHOLD = 0.10   # docs/v04/experiment-spec.md:54, docs/v04/preregistration.md:28


def termination_summary(runs: list[dict[str, Any]], by: tuple[str, ...] = ("model", "workload")) -> dict[tuple, dict[str, Any]]:
    """Input rows need the `by` fields and completion_class (design/runner.py results). A row without
    completion_class is counted as an infrastructure failure, never as an agent ending. Default
    grouping is per model and workload (the v0.4 level-selection rule); pass e.g.
    ("model", "workload", "framing") or ("framing",) for truncation per arm (v0.5)."""
    g: dict[tuple, dict[str, Any]] = defaultdict(lambda: {"n": 0, "agent_ended": 0, "truncation": 0,
                                                          "infrastructure_failure": 0, "by_cap": defaultdict(int)})
    for r in runs:
        c = g[tuple(r[f] for f in by)]
        cls = r.get("completion_class") or "infrastructure_failure"
        c["n"] += 1
        c[cls] += 1
        if cls == "truncation":
            c["by_cap"][r.get("cap") or "unknown"] += 1
    out = {}
    for k, c in g.items():
        n = c["n"]
        tr, inf = c["truncation"] / n, c["infrastructure_failure"] / n
        out[k] = {**{f: c[f] for f in ("n", "agent_ended", "truncation", "infrastructure_failure")},
                  "by_cap": dict(sorted(c["by_cap"].items())), "truncation_rate": tr,
                  "truncation_wilson": wilson(c["truncation"], n), "infrastructure_failure_rate": inf,
                  "failure_or_truncation_rate": tr + inf,
                  # v0.4 names the rate in the singular ("infrastructure failure and truncation rate",
                  # docs/v04/preregistration.md:27); the combined rate is used, which also covers either alone.
                  "confounded_at_10pct": tr + inf >= V04_CONFOUND_THRESHOLD}
    return out
