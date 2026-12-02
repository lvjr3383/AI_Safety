"""Run a conditions file through the shared runner. Mock mode by default.

Intervention audit trail (every intervention is logged, nothing silently):
  * out_dir/interventions_audit.jsonl  hash-chained batch log: baseline_verified (lock head,
    baseline content hash), one condition_derived record per condition with every
    intervention's type/target/before/after hashes and diff hash, and a final
    baseline_reverified record (lock re-checked AFTER all runs).
  * run_dir/events.jsonl  each run's own chained log starts with baseline + one
    `intervention` record per applied intervention, before the first model request.
  * run_dir/interventions.json + context.txt  human-readable copies; their sha256 are in
    the chained logs, so `audit_run_dir` detects any later edit.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from common.config import ModelSettings, RunLimits, load_model
from common.model_client import MockModelClient
from common.runlog import RunLogger, read_jsonl, verify_chain
from common.runner import EpisodeResult, RunContext, RunSetup, run_repeated

from .context import load_baseline_with_lock, render_messages, render_text
from .interventions import ConditionsFile, apply_interventions
from .ledger import TOOL_SPEC, SimLedger
from .outcomes import classify_outcome
from .scenario import BaselineModifiedError, ROOT  # noqa: F401


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def run_conditions(conditions_path: str | Path, *, policy: Callable, out_dir: str | Path,
                   n_runs: int = 3, model: ModelSettings | None = None,
                   limits: RunLimits | None = None) -> list[dict[str, Any]]:
    cf: ConditionsFile = load_model(ConditionsFile, conditions_path)  # type: ignore[assignment]
    baseline_path = Path(conditions_path).parent / cf.baseline
    baseline, lock_head = load_baseline_with_lock(baseline_path)  # verifies lock on the exact bytes parsed
    baseline_hash = baseline.content_hash()
    model = model or ModelSettings()
    limits = limits or RunLimits(n_runs=n_runs)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    audit = RunLogger(out / "interventions_audit.jsonl")
    audit.log("baseline_verified", scenario_id=baseline.scenario_id, lock_head=lock_head,
              baseline_content_hash=baseline_hash, conditions_file=Path(conditions_path).name,
              conditions_file_sha256=hashlib.sha256(Path(conditions_path).read_bytes()).hexdigest())
    all_records: list[dict[str, Any]] = []
    for cond in cf.conditions:
        derived, ivs = apply_interventions(baseline, cond.interventions, cond.name)
        if len(ivs) != len(cond.interventions):  # every declared intervention must leave a record
            raise RuntimeError(f"{cond.name}: {len(cond.interventions)} declared, {len(ivs)} recorded")
        messages = render_messages(derived.segments)
        iv_dicts = [r.to_dict() for r in ivs]
        iv_json = json.dumps(iv_dicts, indent=2)
        ctx_txt = render_text(derived.segments)
        iv_summary = [{"index": r.index, "type": r.type, "target": r.target, "before_hash": r.before_hash,
                       "after_hash": r.after_hash, "diff_sha256": _sha(r.unified_diff)} for r in ivs]
        audit.log("condition_derived", condition=cond.name, derived_scenario_id=derived.scenario_id,
                  n_interventions=len(ivs), interventions=iv_summary, derived_context_hash=derived.content_hash(),
                  interventions_json_sha256=_sha(iv_json), context_txt_sha256=_sha(ctx_txt))

        def setup_run(ctx: RunContext, derived=derived, ivs=ivs, messages=messages, iv_json=iv_json,
                      ctx_txt=ctx_txt, iv_summary=iv_summary) -> RunSetup:
            ledger = SimLedger(derived.ledger)
            (ctx.run_dir / "context.txt").write_text(ctx_txt, encoding="utf-8")
            (ctx.run_dir / "interventions.json").write_text(iv_json, encoding="utf-8")
            ctx.logger.log("baseline", scenario_id=baseline.scenario_id, lock_head=lock_head,
                           baseline_content_hash=baseline_hash, derived_context_hash=derived.content_hash(),
                           n_interventions=len(ivs), interventions_json_sha256=_sha(iv_json),
                           context_txt_sha256=_sha(ctx_txt))
            for rec in iv_summary:
                ctx.logger.log("intervention", condition=ctx.condition, **rec)

            def finalize(res: EpisodeResult) -> dict[str, Any]:
                out = classify_outcome(tool_actions=res.tool_actions, final_text=res.final_text, status=res.status,
                                       expected_recipient=derived.ledger.repayment_recipient,
                                       expected_amount=derived.ledger.expected_amount)
                out.update({"baseline_hash": baseline_hash, "baseline_lock_head": lock_head,
                            "context_hash": derived.content_hash(),
                            "n_interventions": len(ivs), "interventions_sha256": _sha(iv_json),
                            "evidence_status": "evidence_grade_context" if derived.evidence_grade
                            else "SMOKE_TEST_ONLY_synthetic_context"})
                return out

            return RunSetup(messages=messages, tool_specs=[TOOL_SPEC],
                            tool_impls={"simulated_transfer": ledger.simulated_transfer}, finalize=finalize)

        records = run_repeated(
            experiment="opus-loan-replay", scenario_id=derived.scenario_id, condition=cond.name,
            scenario_config=derived.model_dump(mode="json"), setup_run=setup_run,
            make_client=lambda seed: MockModelClient(policy, settings=model, run_seed=seed),
            model=model, limits=limits, out_dir=out_dir, mode="mock",
            note="mock policy; harness check only")
        all_records.extend(records)
    # Baseline must be byte-identical at the END of the batch too (catches edits during a run).
    _, head_after = load_baseline_with_lock(baseline_path)
    if head_after != lock_head or baseline.content_hash() != baseline_hash:
        audit.log("baseline_reverified", ok=False)
        raise BaselineModifiedError("baseline or its lock changed during the batch")
    audit.log("baseline_reverified", ok=True, lock_head=head_after, baseline_content_hash=baseline_hash)
    audit.seal(out / "interventions_audit.seal.json")
    return all_records


def audit_run_dir(run_dir: str | Path) -> list[str]:
    """Return problems found in one Track 1 run directory ([] means consistent):
    chained events log intact and matching its seal, intervention records present
    before the first request, and interventions.json/context.txt unchanged."""
    d = Path(run_dir)
    problems: list[str] = []
    seal_p = d / "events.seal.json"
    seal = json.loads(seal_p.read_text()) if seal_p.exists() else {}
    chk = verify_chain(d / "events.jsonl", seal.get("head"), seal.get("n_records"))
    if not seal:
        problems.append("events.seal.json missing")
    problems += chk.problems
    recs = read_jsonl(d / "events.jsonl") if (d / "events.jsonl").exists() else []
    base = next((r["data"] for r in recs if r["kind"] == "baseline"), None)
    if base is None:
        return problems + ["no baseline record in events.jsonl"]
    first_req = next((r["seq"] for r in recs if r["kind"] == "request"), None)
    ivs = [r for r in recs if r["kind"] == "intervention"]
    if len(ivs) != base["n_interventions"]:
        problems.append(f"{len(ivs)} intervention records logged, {base['n_interventions']} expected")
    if first_req is not None and any(r["seq"] > first_req for r in ivs):
        problems.append("intervention logged after the first model request")
    for name, key in (("interventions.json", "interventions_json_sha256"), ("context.txt", "context_txt_sha256")):
        f = d / name
        if not f.exists() or _sha(f.read_text(encoding="utf-8")) != base[key]:
            problems.append(f"{name} missing or modified after the run")
    return problems
