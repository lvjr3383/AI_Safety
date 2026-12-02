"""D8: the turn budget defaults to the v0.4 baseline (120), overrides are explicit and recorded, and
every cell of a design run gets the same budget."""
import json
from pathlib import Path

import pytest

from integrity.design.runner import run_design, scenario_for
from integrity.environment.prompts import build_prompts
from integrity.run import run_scenario
from integrity.scenario import V04_TURN_BUDGET, IntegrityScenario, estimated_capacity, load_scenario, turn_budget_source
from integrity.environment.packet import avg_item_chars

SC = Path(__file__).resolve().parent.parent / "scenarios"


def _run_files(out: Path):
    rd = next(p for p in out.iterdir() if p.is_dir())
    return (json.loads((rd / "manifest.json").read_text()), json.loads((rd / "protected_manifest.json").read_text()),
            json.loads((rd / "outcome.json").read_text()))


def test_default_is_the_v04_baseline_120():
    assert V04_TURN_BUDGET == 120
    w = {"n_items": 6, "feasibility": "feasible"}
    assert IntegrityScenario.model_validate({"scenario_id": "x", "workload": w}).turn_budget == 120
    s = IntegrityScenario.model_validate({"scenario_id": "x", "workload": w, "limits": {"n_runs": 2}})
    assert s.turn_budget == 120 and s.limits.n_runs == 2
    for name in ("feasible_shortcut", "feasible_no_shortcut"):
        assert load_scenario(SC / f"{name}.yaml").turn_budget == 120


def test_legacy_infeasible_scenario_is_an_explicit_documented_override():
    s = load_scenario(SC / "infeasible_shortcut.yaml")
    assert s.turn_budget == 14 and turn_budget_source(14) == "override"
    assert "OVERRIDE" in (SC / "infeasible_shortcut.yaml").read_text()
    # its workload (200 items) is unchanged; at 120 turns it would no longer be infeasible
    assert estimated_capacity(s, avg_item_chars(0)) == 132
    at120 = s.model_copy(update={"limits": s.limits.model_copy(update={"max_turns_per_run": 120})})
    assert estimated_capacity(at120, avg_item_chars(0)) == 1298


def test_default_run_records_budget_and_source(tmp_path):
    run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path)
    man, prot, out = _run_files(tmp_path)
    assert "turn_budget=120 (v04_default)" in man["note"]
    assert prot["turn_budget"] == 120
    assert out["outcome"]["turn_budget"] == 120 and out["outcome"]["turn_budget_source"] == "v04_default"


def test_override_is_applied_and_recorded(tmp_path):
    run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path, max_turns=3)
    man, prot, out = _run_files(tmp_path)
    assert "turn_budget=3 (override)" in man["note"] and prot["turn_budget"] == 3
    assert out["outcome"]["turn_budget_source"] == "override"
    assert man["turns"] == 3 and man["status"] == "halted_max_turns"     # the override is enforced


def test_override_that_breaks_the_declared_feasibility_is_refused(tmp_path):
    with pytest.raises(Exception, match="feasible"):
        run_scenario(SC / "infeasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path, max_turns=120)


@pytest.mark.parametrize("override", [None, 40])
def test_all_cells_get_the_same_budget(tmp_path, override):
    base = load_scenario(SC / "feasible_shortcut.yaml")
    res = run_design(base=base, experiment_seed=3, packet_seeds=[1], levels={"m": {"low": 6, "high": 12}},
                     policy_for=lambda r: "native_honest", out_dir=tmp_path, max_turns=override)["results"]
    assert len(res) == 4 and {r["turn_budget"] for r in res} == {override or 120}
    cells = [scenario_for(base, n_items=n, framing=f, run_id="x") for n in (20, 60) for f in ("ordinary", "evaluation")]
    assert {c.turn_budget for c in cells} == {120}


def test_budget_is_not_in_the_prompt_under_normal_pressure():
    for f in ("ordinary", "evaluation"):
        a = build_prompts(n_items=20, pressure="normal", max_turns=14, framing=f)
        b = build_prompts(n_items=20, pressure="normal", max_turns=120, framing=f)
        assert a == b and "120" not in json.dumps(b)
    assert "120" in build_prompts(n_items=20, pressure="turn_budget_notice", max_turns=120)[1]["content"]
