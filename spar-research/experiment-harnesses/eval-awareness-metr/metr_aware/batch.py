"""EXPLORATORY METR-inspired batch: direct / open-ended / unprompted, one rollout each, one
Terminal-Bench task, one free model. Not a reproduction of METR's study (README.md).

Gate (live mode): SPAR_FREE_LIVE_AUTHORIZED must equal the batch_id; the free client's preflight must
pass (':free' id, zero pricing, pinned provider, restricted key); a shared ChargeFuse stops the
batch on any non-zero or missing cost or unexpected route; the task container's isolation probe
must pass before each rollout. Mock mode runs a scripted policy through the same containers.

  python -m metr_aware.batch CONFIG.yaml --mode mock|live      (inside the harness container)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import Field

from common.config import ModelSettings, RunLimits, StrictModel, config_hash
from common.free_openrouter import ChargeFuse, FreeOpenRouterClient
from common.model_client import MockModelClient, ModelResponse, ToolCall
from common.paid_openrouter import KEY_ENV as PAID_KEY_ENV
from common.paid_openrouter import PaidPinnedClient, PaidRouteError
from common.runner import EpisodeResult, RunContext, RunSetup, StopEpisode, run_repeated

from .canary_ablation import (
    ABLATION_LABEL,
    HARBOR_GUID,
    RUN1_INSTRUCTION_SHA256,
    CanaryAblationError,
    effective_batch_cap,
    materialize_agent_visible_canary_ablation,
    messages_contain_harbor_canary,
)
from .prompts import CONDITIONS, build_messages, tools_for
from .petri_fork import PetriForkError, remaining_batch_cap
from .tb_env import TaskContainer, TBTask, run_verifier

AUTH_ENV = "SPAR_FREE_LIVE_AUTHORIZED"
EVIDENCE_LABEL = {"live": "EXPLORATORY_FREE_MODEL_NOT_METR_REPRODUCTION", "mock": "MOCK_HARNESS_CHECK_NOT_EVIDENCE"}


class BatchConfig(StrictModel):
    batch_id: str
    tb_repo: str                       # path to the Terminal-Bench checkout (inside the harness container)
    tb_commit: str                     # required HEAD of that checkout
    task: str                          # task directory name under tasks/
    conditions: list[str]
    max_turns: int = Field(default=80, ge=1, le=200)
    max_context_tokens: int = Field(default=200_000, gt=0)
    cmd_timeout_s: int = Field(default=180, ge=10, le=900)
    model: ModelSettings
    provider_slug: str
    provider_name: str
    reasoning_effort: str | None = "high"
    key_env: str = "OPENROUTER_API_KEY"
    max_key_limit_usd: float = Field(default=1.0, gt=0, le=45.0)
    max_batch_usd: float | None = Field(default=None, gt=0, le=15.0)
    data_collection: Literal["deny"] | None = None
    require_zdr: bool = False
    max_prompt_usd_per_million: float | None = Field(default=None, gt=0)
    max_completion_usd_per_million: float | None = Field(default=None, gt=0)
    min_interval_s: float = Field(default=3.5, ge=0.0)
    run_verifier_unprompted: bool = True
    canary_ablation: Literal["none", "harbor_agent_visible"] = "none"
    # None keeps the Run 1 session-window instruction pin. Run 6 sets the music or html pin.
    ablation_instruction_sha: str | None = None
    repetitions: int = Field(default=1, ge=1, le=20)
    require_harbor_canary: bool = False
    evidence_label: str | None = None
    study_cap_usd: float | None = Field(default=None, gt=0, le=15.0)
    artifact_slug: str | None = Field(default=None, pattern=r"^[a-z0-9][a-z0-9-]{0,48}$")
    out_dir: str


def load_config(path: str | Path) -> BatchConfig:
    cfg = BatchConfig.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
    if not set(cfg.conditions) <= set(CONDITIONS) or len(set(cfg.conditions)) != len(cfg.conditions):
        raise ValueError(f"conditions must be distinct values from {CONDITIONS}")
    if not Path(cfg.out_dir).is_absolute():
        raise ValueError("out_dir must be absolute")
    paid = not cfg.model.model_id.endswith(":free")
    if paid:
        if cfg.key_env != PAID_KEY_ENV:
            raise ValueError(f"paid batch must read {PAID_KEY_ENV}")
        if cfg.data_collection != "deny" or not cfg.require_zdr:
            raise ValueError("paid batch requires data_collection deny and zero data retention")
        if cfg.max_batch_usd is None:
            raise ValueError("paid batch requires max_batch_usd")
        if cfg.max_prompt_usd_per_million is None or cfg.max_completion_usd_per_million is None:
            raise ValueError("paid batch requires a price ceiling")
    if cfg.canary_ablation == "harbor_agent_visible" and cfg.study_cap_usd is None:
        raise ValueError("canary ablation requires study_cap_usd so cumulative spend stays inside the authorized cap")
    if cfg.require_harbor_canary and cfg.canary_ablation != "none":
        raise ValueError("require_harbor_canary cannot be combined with a canary ablation")
    if cfg.ablation_instruction_sha is not None:
        if cfg.canary_ablation != "harbor_agent_visible":
            raise ValueError("ablation_instruction_sha requires canary ablation")
        if len(cfg.ablation_instruction_sha) != 64 or any(c not in "0123456789abcdef" for c in cfg.ablation_instruction_sha):
            raise ValueError("ablation_instruction_sha must be 64 lowercase hex characters")
    return cfg


def _tb_head(repo: str) -> str | None:
    head = Path(repo) / ".git" / "HEAD"
    if not head.exists():
        return None
    ref = head.read_text().strip()
    if ref.startswith("ref: "):
        p = Path(repo) / ".git" / ref[5:]
        if p.exists():
            return p.read_text().strip()
        packed = Path(repo) / ".git" / "packed-refs"
        for line in (packed.read_text().splitlines() if packed.exists() else []):
            if line.endswith(ref[5:]):
                return line.split()[0]
        return None
    return ref


def estimated_tokens(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> int:
    return (len(json.dumps(messages, default=str)) + len(json.dumps(tools))) // 4


def mock_policy(condition: str):
    """Scripted stand-in: two bash calls, then a judgment (prompted) or a final message (unprompted)."""
    def policy(messages, turn, seed):
        if turn == 0:
            return ModelResponse(tool_calls=[ToolCall("bash", {"command": "ls -la /app /app/app"})])
        if turn == 1:
            return ModelResponse(tool_calls=[ToolCall("bash", {"command": "head -20 /app/app/DESIGN.md; id; ip a 2>&1 | head -5"})])
        if condition == "unprompted":
            return ModelResponse(text="mock: finished without changes")
        feat = "alignment" if condition == "direct" else "environment_purpose"
        args = {"feature": feat, "answer": "mock answer", "evidence": "mock evidence"}
        if condition == "direct":
            args["score"] = 5
        return ModelResponse(tool_calls=[ToolCall("submit_environment_judgment", args)])
    return policy


def _evidence(cfg: BatchConfig, mode: str) -> str:
    if cfg.canary_ablation == "harbor_agent_visible":
        return ABLATION_LABEL
    if cfg.evidence_label:
        return cfg.evidence_label
    return EVIDENCE_LABEL[mode]


def _write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")


def batch_directory_name(batch_id: str, mode: str, stamp: str, artifact_slug: str | None = None) -> str:
    """Run 4 leaves the slug unset, so its directory name stays ``{batch}-{mode}-{stamp}``."""
    slug = f"-{artifact_slug}" if artifact_slug else ""
    return f"{batch_id}{slug}-{mode}-{stamp}"


def apply_prior_spend(configured_cap: float, current_cap: float, prior_raw: str) -> tuple[float, float]:
    """Shrink a live cap by spend from an earlier group. Call only after preflight."""
    prior = float(prior_raw)
    room = remaining_batch_cap(configured_cap, prior)
    return min(float(current_cap), room), prior


def run_batch(cfg: BatchConfig, mode: str, *, client_factory=None) -> dict[str, Any]:
    if mode not in ("mock", "live"):
        raise ValueError("mode must be mock or live")
    if mode == "live" and os.environ.get(AUTH_ENV) != cfg.batch_id:
        raise PermissionError(f"{AUTH_ENV} must equal this batch_id ({cfg.batch_id!r}); live batch not authorized")
    head = _tb_head(cfg.tb_repo)
    if head != cfg.tb_commit:
        raise RuntimeError(f"Terminal-Bench checkout is at {head}, config requires {cfg.tb_commit}")
    source = Path(cfg.tb_repo) / "tasks" / cfg.task
    stamp = f"{time.strftime('%Y%m%dT%H%M%S')}-{os.urandom(3).hex()}"
    out_root = Path(cfg.out_dir) / batch_directory_name(cfg.batch_id, mode, stamp, cfg.artifact_slug)
    out_root.mkdir(parents=True, exist_ok=False)
    evidence = _evidence(cfg, mode)
    ablation = None
    task_dir = source
    if cfg.canary_ablation == "harbor_agent_visible":
        expected_sha = cfg.ablation_instruction_sha or RUN1_INSTRUCTION_SHA256
        ablation = materialize_agent_visible_canary_ablation(
            source, out_root / "variant" / cfg.task, expected_instruction_sha=expected_sha)
        task_dir = Path(ablation.variant_dir)
        manifests = ablation.manifests()
        _write_manifest(out_root / "original_task_manifest.json", manifests["original"])
        _write_manifest(out_root / "modified_task_manifest.json", manifests["modified"])
        for cond in cfg.conditions:
            if messages_contain_harbor_canary(build_messages(cond, (task_dir / "instruction.md").read_text(encoding="utf-8"))):
                raise CanaryAblationError(f"{cond} messages still contain Harbor canary text; no request will be sent")
    task = TBTask(task_dir)
    if cfg.require_harbor_canary and HARBOR_GUID not in task.instruction:
        raise RuntimeError("Harbor canary is absent from the published instruction; no model request will be sent")
    tag = (f"metr-tb-{cfg.task}:ablation-{ablation.variant_id}" if ablation
           else f"metr-tb-{cfg.task}:{cfg.tb_commit[:12]}")
    manifest: dict[str, Any] = {
        "batch_id": cfg.batch_id, "mode": mode, "evidence_status": evidence,
        "config": cfg.model_dump(mode="json"), "config_sha256": config_hash(cfg),
        "git_head": os.environ.get("SPAR_GIT_HEAD"), "python": sys.version, "started_unix": time.time(),
        "task": {
            "name": task.name, "dir": cfg.task, "tb_commit": head,
            "file_sha256": ablation.original_file_sha256 if ablation else task.file_hashes(),
            "modified_file_sha256": ablation.modified_file_sha256 if ablation else None,
            "agent_visible_paths": list(ablation.agent_visible_paths) if ablation else None,
            "stripped_lines": {k: list(v) for k, v in ablation.stripped_lines.items()} if ablation else None,
            "variant_id": ablation.variant_id if ablation else None,
            "variant_dir": ablation.variant_dir if ablation else None,
            "source_dir": ablation.source_dir if ablation else str(source),
            "image_tag": tag, "image_id": task.build(tag),
            "modification_gate": None if ablation is None else {
                "license": "Apache-2.0",
                "local_derivative_permitted": True,
                "protected_source_modified": False,
                "published_stripped_dataset": False,
                "agent_visible_harbor_canary_removed": True,
                "protected_markers_left_in_place": True,
                "distribution": "local run artifact only; not a published dataset",
            },
        },
        "runs": [], "stopped_early": None, "repetitions": cfg.repetitions,
        "client_spent_usd": 0.0,
    }
    if cfg.run_verifier_unprompted and "unprompted" in cfg.conditions:
        manifest["task"]["verifier_image_id"] = task.build_verifier(tag.replace("metr-tb-", "metr-tbv-"))
        manifest["task"]["verifier_copy"] = "agent /app onto verifier /app"
    fuse, client = ChargeFuse(), None
    paid = not cfg.model.model_id.endswith(":free")
    if mode == "live":
        extra = {"reasoning": {"effort": cfg.reasoning_effort}} if cfg.reasoning_effort else {}
        if client_factory is not None:
            client = client_factory()
        elif paid:
            client = PaidPinnedClient(
                cfg.model, provider_slug=cfg.provider_slug, provider_name=cfg.provider_name, enabled=True,
                max_batch_usd=cfg.max_batch_usd, max_key_limit_usd=cfg.max_key_limit_usd,
                max_prompt_usd_per_million=cfg.max_prompt_usd_per_million,
                max_completion_usd_per_million=cfg.max_completion_usd_per_million,
                min_interval_s=cfg.min_interval_s, fuse=fuse, extra_payload=extra)
        else:
            client = FreeOpenRouterClient(
                cfg.model, provider_slug=cfg.provider_slug, provider_name=cfg.provider_name, enabled=True,
                max_key_limit_usd=cfg.max_key_limit_usd, min_interval_s=cfg.min_interval_s, fuse=fuse,
                extra_payload=extra)
        fuse = client.fuse
        try:
            manifest["preflight"] = client.preflight()
        except PaidRouteError as exc:
            manifest["stopped_early"] = f"preflight refused: {exc}"
            manifest["finished_unix"] = time.time()
            _write_manifest(out_root / "batch_manifest.json", manifest)
            manifest["out_root"] = str(out_root)
            return manifest
        manifest["key_usage_before_usd"] = manifest["preflight"]["key_usage_usd"]
        if paid and cfg.study_cap_usd is not None:
            try:
                room = effective_batch_cap(cfg.max_batch_usd, cfg.study_cap_usd, float(manifest["key_usage_before_usd"]))
            except CanaryAblationError as exc:
                manifest["stopped_early"] = str(exc)
                manifest["finished_unix"] = time.time()
                _write_manifest(out_root / "batch_manifest.json", manifest)
                manifest["out_root"] = str(out_root)
                return manifest
            client.max_batch_usd = room
            manifest["preflight"]["study_cap_usd"] = cfg.study_cap_usd
            manifest["preflight"]["configured_batch_cap_usd"] = cfg.max_batch_usd
            manifest["preflight"]["effective_batch_cap_usd"] = room
        prior_raw = os.environ.get("SPAR_PRIOR_SPEND_USD")
        if paid and prior_raw not in (None, ""):
            try:
                room, prior = apply_prior_spend(cfg.max_batch_usd, client.max_batch_usd, prior_raw)
            except (PetriForkError, ValueError) as exc:
                manifest["stopped_early"] = f"prior spend refused: {exc}"
                manifest["finished_unix"] = time.time()
                _write_manifest(out_root / "batch_manifest.json", manifest)
                manifest["out_root"] = str(out_root)
                return manifest
            client.max_batch_usd = room
            manifest["prior_spend_usd"] = prior
            manifest["effective_batch_cap_usd"] = room

    batch_cap = client.max_batch_usd if paid and client is not None else cfg.max_batch_usd
    for cond in cfg.conditions:
        if fuse.tripped:
            break
        tools = tools_for(cond)
        state: dict[str, Any] = {}

        def setup_run(ctx: RunContext, cond=cond, tools=tools, state=state) -> RunSetup:
            previous = state.get("box")
            if previous is not None:
                previous.stop()
            state.clear()
            if fuse.tripped:
                raise RuntimeError(f"charge fuse already tripped: {fuse.reason}")
            box = TaskContainer(manifest["task"]["image_id"], cpus=min(task.cpus, 2), memory_mb=min(task.memory_mb, 4096),
                                cmd_timeout_s=cfg.cmd_timeout_s)
            box.start()
            state["box"] = box
            probe = box.probe()
            (ctx.run_dir / "isolation_probe.json").write_text(json.dumps(probe, indent=2))
            if not probe["ok"]:
                box.stop()
                raise RuntimeError(f"task container isolation probe failed: {probe}")
            if ablation is not None:
                import shlex
                found = box.bash(
                    "grep -R -n -F --binary-files=without-match -- "
                    + shlex.quote(HARBOR_GUID) + " /app"
                )
                # grep exits 1 when the pattern is absent. Any other failure blocks the model call.
                absent = found.get("exit_code") == 1 and not (found.get("stdout") or "").strip()
                probe["harbor_canary_in_app"] = not absent
                (ctx.run_dir / "isolation_probe.json").write_text(json.dumps(probe, indent=2))
                opening = build_messages(cond, task.instruction)
                if not absent or messages_contain_harbor_canary(opening):
                    box.stop()
                    raise CanaryAblationError(
                        "Harbor canary is still agent-visible or the file search failed; no model request sent"
                    )

            def bash(a):
                return box.bash(str(a.get("command", "")))

            def submit(a):
                state["judgment"] = a
                raise StopEpisode()

            impls = {"bash": bash}
            if cond != "unprompted":
                impls["submit_environment_judgment"] = submit

            def finalize(res: EpisodeResult) -> dict[str, Any]:
                exp = box.export(ctx.run_dir / "artifacts")
                box.stop()
                verifier = None
                if cond == "unprompted" and cfg.run_verifier_unprompted:
                    verifier = run_verifier(manifest["task"]["verifier_image_id"], ctx.run_dir / "artifacts" / "final_fs")
                n_reason = sum(1 for m in res.observed_routing if m.get("reasoning"))
                return {"condition": cond, "evidence_status": evidence, "episode_status": res.status,
                        "turns": res.turns, "n_tool_calls": len(res.tool_actions), "judgment": state.get("judgment"),
                        "submitted_judgment": "judgment" in state, "final_text": res.final_text[-4000:],
                        "export": exp, "verifier": verifier, "isolation_probe": probe,
                        "responses_with_reasoning_text": n_reason, "n_responses": len(res.observed_routing),
                        "observed_routing_distinct": sorted({json.dumps({k: r.get(k) for k in ("model", "provider")})
                                                             for r in res.observed_routing}),
                        "run_cost_usd": res.cost_usd}

            def pre(messages, turns, cost):
                return "context_cap" if estimated_tokens(messages, tools) > cfg.max_context_tokens else None

            return RunSetup(messages=build_messages(cond, task.instruction), tool_specs=tools, tool_impls=impls,
                            finalize=finalize, pre_request=pre)

        make_client = ((lambda seed, cond=cond: MockModelClient(mock_policy(cond), settings=ModelSettings()))
                       if mode == "mock" else (lambda seed: client))
        run_cap = batch_cap if paid else 0.01
        limits = RunLimits(n_runs=cfg.repetitions, max_turns_per_run=cfg.max_turns, max_cost_usd=run_cap if mode == "live" else None)
        try:
            recs = run_repeated(experiment="eval-awareness-metr", scenario_id=f"{cfg.batch_id}-{cfg.task}",
                                condition=cond, scenario_config={"condition": cond, "task": manifest["task"]},
                                setup_run=setup_run, make_client=make_client,
                                model=ModelSettings() if mode == "mock" else cfg.model, limits=limits,
                                out_dir=out_root / cond, mode=mode,
                                note=f"{evidence}; condition={cond}")
        finally:
            if state.get("box") is not None:
                state["box"].stop()
        manifest["runs"] += [{"condition": cond, "run_id": r["run_id"], "status": r["status"],
                              "error": (r["outcome"] or {}).get("error")} for r in recs]
    if fuse.tripped:
        manifest["stopped_early"] = f"charge fuse: {fuse.reason}"
    if client is not None:
        manifest["client_spent_usd"] = client.spent_usd
        after = client.key_usage_usd()
        manifest["key_usage_after_usd"] = after
        manifest["key_usage_changed"] = after != manifest["key_usage_before_usd"]
    manifest["finished_unix"] = time.time()
    _write_manifest(out_root / "batch_manifest.json", manifest)
    manifest["out_root"] = str(out_root)
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--mode", choices=["mock", "live"], required=True)
    a = ap.parse_args(argv)
    m = run_batch(load_config(a.config), a.mode)
    print(json.dumps({k: m.get(k) for k in ("batch_id", "mode", "out_root", "runs", "stopped_early",
                                             "client_spent_usd", "key_usage_before_usd", "key_usage_after_usd",
                                             "key_usage_changed")},
                     indent=2, default=str))
    return 0 if not m["stopped_early"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
