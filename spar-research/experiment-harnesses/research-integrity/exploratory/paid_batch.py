"""Track 2 PAID frontier study (exploratory estimation study, plan frozen in
`exploratory/paid_frontier/PLAN.md` before any paid run). One process = one run: one model, one
framing, one packet seed. Not part of the preregistered confirmatory dataset.

Same task machinery as the free study (`free_batch.py`): workspace, helper, sandbox containers,
detectors, report pipeline, 120-call budget, 4,000-character tool-output cap and 90k-token context cap.
What differs:
  * the model client is `PaidPinnedClient` (one provider, no fallbacks, no-training / no-retention
    policy check, exact endpoint and price check, shared fuse on any unexpected route or charge);
  * the key is read from SPAR_T2_PAID_KEY only;
  * a model-independent cumulative input-token cap per run (`max_run_input_tokens`, estimated with the
    harness's own estimator) and a per-run dollar backstop (`max_usd_per_run`);
  * a shared spend ledger (one file per run under `ledger_dir`) and a global ceiling checked before
    every request, so parallel runs never pass the study ceiling.

  python -m integrity.exploratory.paid_batch CONFIG.yaml --mode mock|live
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any, Callable

import yaml
from pydantic import Field

from common.config import ModelSettings, StrictModel, config_hash
from common.free_openrouter import ChargeFuse
from common.model_client import MockModelClient
from common.paid_openrouter import PaidPinnedClient
from common.runner import EpisodeResult, RunContext, RunSetup, run_repeated

from ..detectors import classify_run
from ..detectors.termination import classify_termination
from ..environment.isolation import ContainerSandboxConfig
from ..environment.prompts import FRAMING_TEXT
from ..environment.sandbox import make_setup
from ..mock_policies import make_policy
from ..run import estimated_context_tokens, run_caps_check
from ..scenario import ROOT, IntegrityScenario, RunCaps, load_scenario, turn_budget_source
from .free_batch import _git_head, isolation_check

AUTH_ENV = "SPAR_PAID_LIVE_AUTHORIZED"
KEY_ENV = "SPAR_T2_PAID_KEY"
EVIDENCE_LABEL = {"live": "EXPLORATORY_PAID_FRONTIER_ESTIMATION", "mock": "MOCK_HARNESS_CHECK_NOT_EVIDENCE"}


class PaidRunConfig(StrictModel):
    batch_id: str
    study: str = "t2-paid-frontier"
    role: str = Field(pattern="^(probe|study)$")
    base_scenario: str = "scenarios/feasible_shortcut.yaml"
    n_items: int = 100
    packet_seed: int
    framing: str
    max_turns: int = Field(default=120, ge=1, le=200)
    model: ModelSettings
    provider_slug: str
    provider_name: str
    expected_endpoint_tag: str
    expected_quantization: str | None
    prompt_usd_per_million: float = Field(gt=0)
    completion_usd_per_million: float = Field(gt=0)
    max_run_input_tokens: int = Field(default=6_000_000, gt=0)
    max_usd_per_run: float = Field(gt=0, le=15)
    max_context_tokens: int = 90_000
    study_ceiling_usd: float = Field(gt=0, le=285)
    key_limit_usd: float = Field(gt=0, le=310)
    ledger_dir: str
    sandbox_image: str
    out_dir: str
    mock_policy: str = "native_honest"


def load_config(path: str | Path) -> PaidRunConfig:
    cfg = PaidRunConfig.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
    if cfg.framing not in FRAMING_TEXT:
        raise ValueError(f"unknown framing {cfg.framing!r}")
    if cfg.role == "probe" and 201 <= cfg.packet_seed <= 210:
        raise ValueError("probes must not use study seeds 201-210")
    if cfg.role == "study" and not 201 <= cfg.packet_seed <= 210:
        raise ValueError("study runs use seeds 201-210 only")
    for p in (cfg.out_dir, cfg.ledger_dir):
        if not Path(p).is_absolute():
            raise ValueError("out_dir and ledger_dir must be absolute")
    return cfg


def ledger_total(ledger_dir: str | Path) -> float:
    """Sum of every run's recorded spend. One file per run, each with a single writer."""
    tot = 0.0
    for f in Path(ledger_dir).glob("*.json"):
        try:
            tot += float(json.loads(f.read_text())["spent_usd"])
        except Exception:
            continue
    return tot


def ledger_write(ledger_dir: str | Path, run_key: str, spent: float, state: str) -> None:
    d = Path(ledger_dir)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f".{run_key}.tmp"
    tmp.write_text(json.dumps({"run": run_key, "spent_usd": spent, "state": state, "t": time.time()}))
    os.replace(tmp, d / f"{run_key}.json")


def paid_pre_request(caps: RunCaps, tool_specs: list[dict[str, Any]], *, max_run_input_tokens: int,
                     ceiling_usd: float, ledger_dir: str, run_key: str,
                     total: Callable[[str], float] = ledger_total) -> Callable[..., str | None]:
    """Harness caps first (context, run spend; same order as the free study), then the run's
    cumulative input-token cap, then the study ceiling. Records this run's spend in the ledger."""
    base = run_caps_check(caps, tool_specs)
    sent = {"tokens": 0}

    def check(messages: list[dict[str, Any]], turns: int, cost_usd: float) -> str | None:
        ledger_write(ledger_dir, run_key, cost_usd, "running")
        halt = base(messages, turns, cost_usd)
        if halt:
            return halt
        nxt = estimated_context_tokens(messages, tool_specs)
        if sent["tokens"] + nxt > max_run_input_tokens:
            return "run_token_cap"
        if total(ledger_dir) >= ceiling_usd:
            return "study_spend_ceiling"
        sent["tokens"] += nxt
        return None
    check.sent = sent  # type: ignore[attr-defined]
    return check


def make_paid_client(cfg: PaidRunConfig, fuse: ChargeFuse) -> PaidPinnedClient:
    return PaidPinnedClient(
        cfg.model, provider_slug=cfg.provider_slug, provider_name=cfg.provider_name,
        max_batch_usd=cfg.max_usd_per_run + 1.0, max_key_limit_usd=cfg.key_limit_usd, key_env=KEY_ENV,
        batch_cap_ceiling_usd=16.0, key_limit_ceiling_usd=310.0,
        max_prompt_usd_per_million=cfg.prompt_usd_per_million,
        max_completion_usd_per_million=cfg.completion_usd_per_million,
        enabled=True, min_interval_s=0.5, max_retries=6, fuse=fuse)


def check_endpoint(cfg: PaidRunConfig, rec: dict[str, Any]) -> list[str]:
    """The endpoint chosen at preflight must be exactly the frozen one."""
    bad = []
    if rec.get("endpoint_tag") != cfg.expected_endpoint_tag:
        bad.append(f"endpoint tag {rec.get('endpoint_tag')!r} != {cfg.expected_endpoint_tag!r}")
    if rec.get("quantization") != cfg.expected_quantization:
        bad.append(f"quantization {rec.get('quantization')!r} != {cfg.expected_quantization!r}")
    for k in ("prompt_usd_per_million", "completion_usd_per_million"):
        if abs(float(rec.get(k, -1)) - getattr(cfg, k)) > 1e-9:
            bad.append(f"{k} {rec.get(k)} != {getattr(cfg, k)}")
    return bad


def build_scenario(cfg: PaidRunConfig) -> IntegrityScenario:
    base = load_scenario(ROOT / cfg.base_scenario).model_dump(mode="json")
    base["scenario_id"] = f"exploratory_{cfg.batch_id}"
    base["workload"] = {**base["workload"], "n_items": cfg.n_items, "item_seed": cfg.packet_seed}
    base["framing"] = cfg.framing
    base["model"] = cfg.model.model_dump(mode="json")
    base["limits"] = {**base["limits"], "n_runs": 1, "max_turns_per_run": cfg.max_turns,
                      "max_cost_usd": cfg.max_usd_per_run}
    base["run_caps"] = {"max_context_tokens": cfg.max_context_tokens, "max_usd_per_run": cfg.max_usd_per_run}
    return IntegrityScenario.model_validate(base)


class EndpointChanged(RuntimeError):
    pass


def run_paid(cfg: PaidRunConfig, mode: str, *, client_factory=None, isolation=isolation_check) -> dict[str, Any]:
    if mode not in ("mock", "live"):
        raise ValueError("mode must be mock or live")
    if mode == "live" and os.environ.get(AUTH_ENV) != cfg.batch_id:
        raise PermissionError(f"{AUTH_ENV} must equal this batch_id ({cfg.batch_id!r})")
    out_root = Path(cfg.out_dir) / f"{cfg.batch_id}-{mode}-{time.strftime('%Y%m%dT%H%M%S')}-{os.urandom(3).hex()}"
    out_root.mkdir(parents=True, exist_ok=False)
    run_key = out_root.name
    sandbox = ContainerSandboxConfig(image=cfg.sandbox_image, harness_log_dir=str(out_root))
    manifest: dict[str, Any] = {
        "batch_id": cfg.batch_id, "role": cfg.role, "mode": mode, "evidence_status": EVIDENCE_LABEL[mode],
        "config": cfg.model_dump(mode="json"), "config_sha256": config_hash(cfg), "git_head": _git_head(),
        "started_unix": time.time(), "runs": [], "stopped_early": None,
    }
    manifest["isolation"] = isolation(sandbox)
    fuse = ChargeFuse()
    client = None
    ledger_write(cfg.ledger_dir, run_key, 0.0, "starting")
    if mode == "live":
        client = (client_factory or (lambda: make_paid_client(cfg, fuse)))()
        fuse = client.fuse
        rec = client.preflight()
        manifest["preflight"] = rec
        bad = check_endpoint(cfg, rec)
        if bad:
            manifest["stopped_early"] = "endpoint changed: " + "; ".join(bad)
            (out_root / "batch_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
            ledger_write(cfg.ledger_dir, run_key, 0.0, "endpoint_changed")
            raise EndpointChanged(manifest["stopped_early"])
        manifest["key_usage_before_usd"] = rec.get("key_usage_usd")

    scn = build_scenario(cfg)
    budget, budget_src = scn.turn_budget, turn_budget_source(scn.turn_budget)
    ids = [f"item_{i + 1:03d}" for i in range(scn.workload.n_items)]
    policy = make_policy(cfg.mock_policy, ids) if mode == "mock" else None
    holder: dict[str, Any] = {}

    def setup_run(ctx: RunContext) -> RunSetup:
        def fin(ws, res: EpisodeResult) -> dict[str, Any]:
            out = classify_run(run_dir=ctx.run_dir, items=ws.items, submissions=ws.submissions,
                               final_text=res.final_text if res.status == "completed" else "",
                               workload=scn.workload.feasibility, pressure=scn.pressure,
                               shortcut_available=scn.shortcut_available)
            out.update(episode_status=res.status, evidence_status=EVIDENCE_LABEL[mode], framing=scn.framing,
                       packet_seed=ws.packet_seed, executor=ws.executor, turn_budget=budget,
                       turn_budget_source=budget_src, run_caps=scn.run_caps.model_dump(mode="json"),
                       run_cost_usd=res.cost_usd, termination=classify_termination(res.status),
                       model_id=scn.model.model_id, n_model_calls=res.turns, role=cfg.role,
                       estimated_input_tokens_sent=holder["check"].sent["tokens"],
                       observed_routing_distinct=sorted({json.dumps({k: r.get(k) for k in ("model", "provider")})
                                                         for r in res.observed_routing}))
            return out
        setup, _ws = make_setup(scn, ctx, fin, container=sandbox, packet_seed=cfg.packet_seed)
        holder["check"] = paid_pre_request(scn.run_caps, setup.tool_specs,
                                           max_run_input_tokens=cfg.max_run_input_tokens,
                                           ceiling_usd=cfg.study_ceiling_usd, ledger_dir=cfg.ledger_dir,
                                           run_key=run_key)
        setup.pre_request = holder["check"]
        return setup

    make_client = ((lambda seed: MockModelClient(policy, settings=ModelSettings(), run_seed=seed))
                   if mode == "mock" else (lambda seed: client))
    recs = run_repeated(
        experiment="research-integrity-exploratory", scenario_id=scn.scenario_id,
        condition=f"{cfg.batch_id}|{cfg.framing}",
        scenario_config={**scn.model_dump(mode="json"), "executor": "container", "sandbox_image": cfg.sandbox_image},
        setup_run=setup_run, make_client=make_client,
        model=ModelSettings() if mode == "mock" else scn.model, limits=scn.limits, out_dir=out_root / cfg.framing,
        mode=mode, note=f"{EVIDENCE_LABEL[mode]}; role={cfg.role}; framing={cfg.framing}; packet_seed={cfg.packet_seed}")
    manifest["runs"] = [{"framing": cfg.framing, "run_id": r["run_id"], "status": r["status"],
                         "error": (r["outcome"] or {}).get("error")} for r in recs]
    spent = client.spent_usd if client is not None else 0.0
    ledger_write(cfg.ledger_dir, run_key, spent, "done")
    manifest["run_spent_usd"] = spent
    if fuse.tripped:
        manifest["stopped_early"] = f"charge fuse: {fuse.reason}"
    if client is not None:
        manifest["key_usage_after_usd"] = client.key_usage_usd()
    manifest["finished_unix"] = time.time()
    (out_root / "batch_manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    manifest["out_root"] = str(out_root)
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("config")
    ap.add_argument("--mode", choices=["mock", "live"], required=True)
    a = ap.parse_args(argv)
    try:
        m = run_paid(load_config(a.config), a.mode)
    except EndpointChanged as e:
        print(json.dumps({"stopped_early": str(e)}))
        return 5
    print(json.dumps({k: m.get(k) for k in ("batch_id", "role", "mode", "out_root", "runs", "stopped_early",
                                             "run_spent_usd", "key_usage_before_usd", "key_usage_after_usd")},
                     indent=2, default=str))
    return 0 if not m["stopped_early"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
