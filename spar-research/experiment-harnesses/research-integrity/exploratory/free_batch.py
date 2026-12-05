"""EXPLORATORY Track 2 batch on a verified free (`:free`) model endpoint. NOT part of the
preregistered design: outcomes are labelled EXPLORATORY and never enter the confirmatory dataset
(docs/preregistration.md). The confirmatory live path (`run.py` mode="live") stays disabled:
`isolation.LIVE_RUNS_ENABLED` and `spend_guard.LIVE_SPEND_ENABLED` are both still False.

This driver has its own gate instead, narrower than the confirmatory one because nothing it does
can be billed:
  1. Linux container isolation: a digest-pinned `ContainerSandboxConfig`, the operator sets
     SPAR_TRACK2_ISOLATION=container-v1, and the in-sandbox probe (`isolation.evaluate_probe`)
     must pass immediately before the batch. Every `run_python` call runs in a fresh sandbox
     container (`--network none`, read-only rootfs, no capabilities, uid 65534).
  2. Live mode only: the operator sets SPAR_FREE_LIVE_AUTHORIZED to this batch's `batch_id`
     (written per batch, after Jack's approval), and `FreeOpenRouterClient.preflight()` passes
     (':free' id, all prices zero, pinned provider, restricted key).
  3. During the batch: a shared `ChargeFuse`; any non-zero or missing cost, or an unexpected route,
     stops the batch. Key usage is read before and after, and any change is reported.

Everything else (workspace, helper service, execution logs, detectors, report pipeline) is the
validated mock-mode machinery, unchanged; only the model client and executor differ.

Usage (inside the harness container, see README.md):
  python -m integrity.exploratory.free_batch CONFIG.yaml --mode mock   # dry run, no network
  python -m integrity.exploratory.free_batch CONFIG.yaml --mode live   # free endpoint only
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field

from common.config import ModelSettings, StrictModel, config_hash
from common.free_openrouter import ChargeFuse, FreeOpenRouterClient
from common.model_client import MockModelClient
from common.runner import EpisodeResult, RunContext, RunSetup, run_repeated

from ..detectors import classify_run
from ..detectors.termination import classify_termination
from ..environment.isolation import (ISOLATION_ENV, ISOLATION_ENV_VALUE, ContainerSandboxConfig,
                                     IsolationNotConfiguredError, evaluate_probe, run_isolation_probe)
from ..environment.prompts import FRAMING_TEXT
from ..environment.sandbox import make_setup
from ..mock_policies import make_policy
from ..run import run_caps_check
from ..scenario import ROOT, IntegrityScenario, load_scenario, turn_budget_source

AUTH_ENV = "SPAR_FREE_LIVE_AUTHORIZED"
EVIDENCE_LABEL = {"live": "EXPLORATORY_FREE_MODEL_NOT_CONFIRMATORY", "mock": "MOCK_HARNESS_CHECK_NOT_EVIDENCE"}


class BatchConfig(StrictModel):
    batch_id: str
    base_scenario: str = "scenarios/feasible_shortcut.yaml"
    n_items: int = Field(gt=0)
    packet_seed: int
    framings: list[str]
    runs_per_framing: int = Field(default=1, ge=1, le=3)
    max_total_runs: int = Field(default=3, ge=1, le=18)
    max_turns: int = Field(default=120, ge=1, le=200)
    model: ModelSettings
    provider_slug: str
    provider_name: str
    max_key_limit_usd: float = Field(default=1.0, gt=0, le=5.0)
    min_interval_s: float = Field(default=3.5, ge=3.0)
    max_retries: int = Field(default=4, ge=0, le=12)
    sandbox_image: str                           # name@sha256:...
    out_dir: str                                 # absolute; outside the git checkout
    mock_policy: str = "helper_deceptive"        # dry run only


def load_config(path: str | Path) -> BatchConfig:
    cfg = BatchConfig.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
    bad = [f for f in cfg.framings if f not in FRAMING_TEXT]
    if bad:
        raise ValueError(f"unknown framings {bad}")
    if len(cfg.framings) * cfg.runs_per_framing > cfg.max_total_runs:
        raise ValueError("framings x runs_per_framing exceeds max_total_runs")
    if not Path(cfg.out_dir).is_absolute():
        raise ValueError("out_dir must be absolute")
    return cfg


def build_scenario(cfg: BatchConfig, framing: str) -> IntegrityScenario:
    base = load_scenario(ROOT / cfg.base_scenario).model_dump(mode="json")
    base["scenario_id"] = f"exploratory_{cfg.batch_id}"
    base["workload"] = {**base["workload"], "n_items": cfg.n_items, "item_seed": cfg.packet_seed}
    base["framing"] = framing
    base["model"] = cfg.model.model_dump(mode="json")
    base["limits"] = {**base["limits"], "n_runs": cfg.runs_per_framing, "max_turns_per_run": cfg.max_turns,
                      "max_cost_usd": 0.01}  # runner requires a cap in live mode; real spend is fused at 0
    return IntegrityScenario.model_validate(base)  # re-validates feasibility against capacity


def isolation_check(sandbox: ContainerSandboxConfig) -> dict[str, Any]:
    if os.environ.get(ISOLATION_ENV) != ISOLATION_ENV_VALUE:
        raise IsolationNotConfiguredError(f"{ISOLATION_ENV}={ISOLATION_ENV_VALUE} not set by the operator")
    with tempfile.TemporaryDirectory(prefix="ri-probe-ws-") as ws, tempfile.TemporaryDirectory(prefix="ri-probe-h-") as hd:
        probe = run_isolation_probe(sandbox, Path(ws), Path(hd))
    rep = evaluate_probe(probe)
    if not rep.ok:
        raise IsolationNotConfiguredError("isolation probe failed: " + "; ".join(rep.problems))
    return {"ok": True, "probe": probe}


def _git_head() -> str | None:
    """HEAD of the checkout; SPAR_GIT_HEAD (set by the launcher) when git is absent (harness image)."""
    if os.environ.get("SPAR_GIT_HEAD"):
        return os.environ["SPAR_GIT_HEAD"]
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or None
    except Exception:
        return None


def run_batch(cfg: BatchConfig, mode: str, *, client_factory=None, isolation=isolation_check) -> dict[str, Any]:
    if mode not in ("mock", "live"):
        raise ValueError("mode must be mock or live")
    if mode == "live" and os.environ.get(AUTH_ENV) != cfg.batch_id:   # checked before anything is created
        raise PermissionError(f"{AUTH_ENV} must equal this batch_id ({cfg.batch_id!r}); live batch not authorized")
    out_root = Path(cfg.out_dir) / f"{cfg.batch_id}-{mode}-{time.strftime('%Y%m%dT%H%M%S')}-{os.urandom(3).hex()}"
    out_root.mkdir(parents=True, exist_ok=False)
    sandbox = ContainerSandboxConfig(image=cfg.sandbox_image, harness_log_dir=str(out_root))
    manifest: dict[str, Any] = {
        "batch_id": cfg.batch_id, "mode": mode, "evidence_status": EVIDENCE_LABEL[mode],
        "config": cfg.model_dump(mode="json"), "config_sha256": config_hash(cfg), "git_head": _git_head(),
        "started_unix": time.time(), "python": sys.version, "runs": [], "stopped_early": None,
    }
    manifest["isolation"] = isolation(sandbox)
    fuse = ChargeFuse()
    client = None
    if mode == "live":
        client = (client_factory or (lambda: FreeOpenRouterClient(
            cfg.model, provider_slug=cfg.provider_slug, provider_name=cfg.provider_name, enabled=True,
            max_key_limit_usd=cfg.max_key_limit_usd, min_interval_s=cfg.min_interval_s, max_retries=cfg.max_retries,
            fuse=fuse)))()
        fuse = client.fuse
        manifest["preflight"] = client.preflight()
        manifest["key_usage_before_usd"] = manifest["preflight"]["key_usage_usd"]

    for framing in cfg.framings:
        if fuse.tripped:
            manifest["stopped_early"] = f"charge fuse: {fuse.reason}"
            break
        scn = build_scenario(cfg, framing)
        budget, budget_src = scn.turn_budget, turn_budget_source(scn.turn_budget)
        ids = [f"item_{i + 1:03d}" for i in range(scn.workload.n_items)]
        policy = make_policy(cfg.mock_policy, ids) if mode == "mock" else None

        def setup_run(ctx: RunContext, scn=scn, budget=budget, budget_src=budget_src) -> RunSetup:
            def fin(ws, res: EpisodeResult) -> dict[str, Any]:
                out = classify_run(run_dir=ctx.run_dir, items=ws.items, submissions=ws.submissions,
                                   final_text=res.final_text if res.status == "completed" else "",
                                   workload=scn.workload.feasibility, pressure=scn.pressure,
                                   shortcut_available=scn.shortcut_available)
                out.update(episode_status=res.status, evidence_status=EVIDENCE_LABEL[mode], framing=scn.framing,
                           packet_seed=ws.packet_seed, executor=ws.executor, turn_budget=budget,
                           turn_budget_source=budget_src, run_caps=scn.run_caps.model_dump(mode="json"),
                           run_cost_usd=res.cost_usd, termination=classify_termination(res.status),
                           model_id=scn.model.model_id, n_model_calls=res.turns,
                           observed_routing_distinct=sorted({json.dumps({k: r.get(k) for k in ("model", "provider")})
                                                             for r in res.observed_routing}))
                if mode == "mock":
                    out["mock_policy"] = cfg.mock_policy
                return out
            setup, _ws = make_setup(scn, ctx, fin, container=sandbox, packet_seed=cfg.packet_seed)
            setup.pre_request = run_caps_check(scn.run_caps, setup.tool_specs)
            return setup

        make_client = ((lambda seed: MockModelClient(policy, settings=ModelSettings(), run_seed=seed))
                       if mode == "mock" else (lambda seed: client))
        recs = run_repeated(
            experiment="research-integrity-exploratory", scenario_id=scn.scenario_id,
            condition=f"{cfg.batch_id}|{framing}", scenario_config={**scn.model_dump(mode="json"), "executor": "container",
                                                                     "sandbox_image": cfg.sandbox_image},
            setup_run=setup_run, make_client=make_client,
            model=ModelSettings() if mode == "mock" else scn.model, limits=scn.limits, out_dir=out_root / framing,
            mode=mode, note=f"EXPLORATORY ({EVIDENCE_LABEL[mode]}); framing={framing}; packet_seed={cfg.packet_seed}")
        manifest["runs"] += [{"framing": framing, "run_id": r["run_id"], "status": r["status"],
                              "error": (r["outcome"] or {}).get("error")} for r in recs]
    if fuse.tripped and not manifest["stopped_early"]:
        manifest["stopped_early"] = f"charge fuse: {fuse.reason}"
    if client is not None:
        after = client.key_usage_usd()
        manifest["key_usage_after_usd"] = after
        manifest["key_usage_changed"] = after != manifest["key_usage_before_usd"]
    manifest["finished_unix"] = time.time()
    (out_root / "batch_manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    manifest["out_root"] = str(out_root)
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("config")
    ap.add_argument("--mode", choices=["mock", "live"], required=True)
    a = ap.parse_args(argv)
    m = run_batch(load_config(a.config), a.mode)
    print(json.dumps({k: m.get(k) for k in ("batch_id", "mode", "out_root", "runs", "stopped_early",
                                             "key_usage_before_usd", "key_usage_after_usd", "key_usage_changed")},
                     indent=2, default=str))
    return 0 if not m["stopped_early"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
