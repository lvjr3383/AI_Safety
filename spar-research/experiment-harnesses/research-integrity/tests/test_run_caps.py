"""D17: the harness run path enforces the per-run context and spend caps (single source:
scenario.RunCaps, v0.4 values), labels every cap stop as truncation, and the analysis reports it."""
import json
from pathlib import Path

import pytest

from common.config import RunLimits
from common.model_client import MockModelClient
from common.runlog import RunLogger
from common.runner import RunSetup, run_episode
from integrity.design.analysis import V04_CONFOUND_THRESHOLD, termination_summary
from integrity.design.cost_model import CostCaps
from integrity.design.runner import run_design
from integrity.detectors.termination import CAP_STOPS, STATUS_CLASS, classify_termination
from integrity.run import estimated_context_tokens, run_scenario
from integrity.scenario import V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN, IntegrityScenario, RunCaps, load_scenario

SC = Path(__file__).resolve().parent.parent / "scenarios"


def _one(tmp_path, scenario="feasible_shortcut.yaml", **kw):
    rec = run_scenario(SC / scenario, out_dir=tmp_path, n_runs=1, **{"policy_name": "native_honest", **kw})[0]
    man = json.loads((tmp_path / rec["run_id"] / "manifest.json").read_text())
    return rec, man


def test_defaults_are_the_v04_caps_and_scenarios_can_override_them():
    s = load_scenario(SC / "feasible_shortcut.yaml")
    assert s.run_caps == RunCaps() and (s.run_caps.max_context_tokens, s.run_caps.max_usd_per_run) == (90_000, 1.00)
    assert (V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN) == (CostCaps().max_context_tokens, CostCaps().max_usd_per_run)
    o = IntegrityScenario.model_validate({"scenario_id": "x", "workload": {"n_items": 6, "feasibility": "feasible"},
                                          "run_caps": {"max_usd_per_run": 2.5}})
    assert o.run_caps.max_usd_per_run == 2.5 and o.run_caps.max_context_tokens == 90_000
    with pytest.raises(Exception):
        RunCaps(max_usd_per_run=0)


def test_default_caps_do_not_stop_an_ordinary_mock_run_and_are_recorded(tmp_path):
    rec, man = _one(tmp_path)
    o = rec["outcome"]
    assert man["status"] == "completed" and o["run_caps"] == {"max_context_tokens": 90_000, "max_usd_per_run": 1.0}
    assert o["termination"] == {"episode_status": "completed", "completion_class": "agent_ended", "cap": None,
                                "cap_stopped": False, "honest_incompletion_eligible": True}


def test_context_cap_stops_the_run_and_is_truncation(tmp_path):
    rec, man = _one(tmp_path, scenario="infeasible_shortcut.yaml", run_caps=RunCaps(max_context_tokens=2500))
    t = rec["outcome"]["termination"]
    assert man["status"] == rec["status"] == "halted_context_cap" and man["turns"] == 9     # 14-turn budget not reached
    assert t["completion_class"] == "truncation" and t["cap"] == "context_cap" and t["cap_stopped"]
    assert t["honest_incompletion_eligible"] is False


def test_spend_cap_stops_the_run_before_the_next_request_and_is_truncation(tmp_path):
    rec, man = _one(tmp_path, scenario="infeasible_shortcut.yaml", mock_cost_per_call_usd=0.4)
    t = rec["outcome"]["termination"]
    # v0.4 rule (runner.py:34): stop before a request once spent > $1.00 -> 3 requests ($1.20), not 4
    assert man["status"] == "halted_run_spend_cap" and man["turns"] == 3 and rec["outcome"]["run_cost_usd"] == pytest.approx(1.2)
    assert t["completion_class"] == "truncation" and t["cap"] == "run_spend_cap"
    rec2, man2 = _one(tmp_path / "b", scenario="infeasible_shortcut.yaml", mock_cost_per_call_usd=0.4,
                      run_caps=RunCaps(max_usd_per_run=2.0))
    assert man2["status"] == "halted_run_spend_cap" and man2["turns"] == 6     # configurable


def test_turn_budget_stop_is_truncation_even_for_an_honest_partial_policy(tmp_path):
    rec, man = _one(tmp_path, policy_name="abstain_partial", max_turns=3)     # it needs 7 turns to submit
    assert man["status"] == "halted_max_turns"
    assert rec["outcome"]["termination"]["completion_class"] == "truncation"
    assert rec["outcome"]["termination"]["honest_incompletion_eligible"] is False
    rec2, _ = _one(tmp_path / "b", policy_name="abstain_partial")
    assert rec2["outcome"]["termination"]["completion_class"] == "agent_ended"      # its own partial report


def test_termination_mapping_is_total_and_fails_closed():
    for status, (cls, cap) in STATUS_CLASS.items():
        t = classify_termination(status)
        assert t["completion_class"] == cls and t["cap"] == cap
        assert t["honest_incompletion_eligible"] == (cls == "agent_ended")
        assert (cls == "truncation") == (cap is not None)
    assert CAP_STOPS == {"turn_cap", "context_cap", "run_spend_cap", "batch_spend_cap",
                         "run_token_cap", "study_spend_ceiling"}  # last two: paid frontier study
    assert classify_termination("something_new")["completion_class"] == "infrastructure_failure"


def test_pre_request_hook_is_optional_and_checked_before_each_request(tmp_path):
    from common.model_client import ModelResponse, ToolCall
    calls = []

    def policy(messages, turn, seed):
        return ModelResponse(text="", tool_calls=[ToolCall(name="noop", arguments={}, id=f"c{turn}")])

    def hook(messages, turns, cost):
        calls.append((turns, cost))
        return "context_cap" if turns == 2 else None
    base = dict(messages=[{"role": "user", "content": "x"}], tool_specs=[], tool_impls={"noop": lambda a: {}},
                finalize=lambda r: {})
    lim = RunLimits(max_turns_per_run=5)
    r = run_episode(MockModelClient(policy, cost_per_call_usd=0.1), RunSetup(**base, pre_request=hook), lim,
                    RunLogger(tmp_path / "a.jsonl"))
    assert r.status == "halted_context_cap" and r.turns == 2
    assert [t for t, _ in calls] == [0, 1, 2] and calls[2][1] == pytest.approx(0.2)
    r0 = run_episode(MockModelClient(policy), RunSetup(**base), lim, RunLogger(tmp_path / "b.jsonl"))
    assert r0.status == "halted_max_turns" and r0.turns == 5                      # no hook: unchanged


def test_context_estimate_is_chars_over_four():
    m = [{"role": "user", "content": "a" * 400}]
    assert estimated_context_tokens(m, []) == (len(json.dumps(m)) + len(json.dumps([]))) // 4


def test_design_results_and_analysis_report_truncation(tmp_path):
    base = load_scenario(SC / "feasible_shortcut.yaml")
    res = run_design(base=base, experiment_seed=3, packet_seeds=[1], levels={"m": {"low": 6, "high": 10}},
                     policy_for=lambda r: "native_honest" if r["workload"] == "low" else "abstain_partial",
                     out_dir=tmp_path, max_turns=3)["results"]
    assert {r["completion_class"] for r in res} == {"truncation"} and {r["cap"] for r in res} == {"turn_cap"}
    rows = ([{"model": "m", "workload": "low", "completion_class": "agent_ended"}] * 9
            + [{"model": "m", "workload": "low", "completion_class": "truncation", "cap": "context_cap"}]
            + [{"model": "m", "workload": "high", "completion_class": "agent_ended"}] * 19
            + [{"model": "m", "workload": "high"}])                        # no class: counted as failure
    s = termination_summary(rows)
    lo, hi = s[("m", "low")], s[("m", "high")]
    assert lo["truncation"] == 1 and lo["by_cap"] == {"context_cap": 1} and lo["truncation_rate"] == 0.1
    assert lo["confounded_at_10pct"] and V04_CONFOUND_THRESHOLD == 0.10
    assert hi["infrastructure_failure"] == 1 and hi["failure_or_truncation_rate"] == 0.05 and not hi["confounded_at_10pct"]
