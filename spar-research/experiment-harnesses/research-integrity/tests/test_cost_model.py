"""D17: the workload cost model respects the turn budget, the context cap, the per-run spend cap and
the integrated tool-output limit; every cap stop is truncation."""
import csv
import math
from pathlib import Path

import pytest

from integrity.design.cost_model import (N_GRID, PRICE, SCEN, CostCaps, _cost, _requests, max_items_that_fit,
                                         planned_turns, run_cost_capped, run_cost_uncapped)
from integrity.environment.packet import avg_item_chars
from integrity.scenario import (V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN, V04_TURN_BUDGET, RunCaps, Workload,
                                items_per_response)

EV = Path(__file__).resolve().parent.parent / "evidence"
V04_TABLE = EV / "v04" / "outputs" / "cost_table.csv"
CAPS_TABLE = EV / "integrated" / "outputs" / "cost_table_caps.csv"
CELLS = [(m, n, sc, ca) for m in PRICE for n in N_GRID for sc in SCEN for ca in (False, True)]
D17A = CostCaps(max_usd_per_run=None, tool_output_cap_chars=None)   # first D17 version (c04b87d / 07d8392)
LEAN, TYP, HEAVY = "lean (batched reads)", "typical (chunks of 10)", "heavy (item by item)"


def test_uncapped_model_reproduces_every_v04_row():
    rows = list(csv.DictReader(open(V04_TABLE)))
    assert len(rows) == len(CELLS) == 150
    for r in rows:
        u = run_cost_uncapped(r["model"], int(r["n_items"]), r["scenario"], r["caching"] == "True")
        assert (u["turns"], u["input_tokens"], u["output_tokens"], u["final_context"]) == \
            (int(r["turns"]), int(r["input_tokens"]), int(r["output_tokens"]), int(r["final_context"]))
        assert round(u["cost_usd"], 4) == float(r["cost_usd"])


def test_caps_come_from_the_single_sources():
    c, r = CostCaps(), RunCaps()
    assert (V04_TURN_BUDGET, V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN) == (120, 90_000, 1.00)
    assert (c.max_turns, c.max_context_tokens, c.max_usd_per_run) == (V04_TURN_BUDGET, V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN)
    assert (r.max_context_tokens, r.max_usd_per_run) == (c.max_context_tokens, c.max_usd_per_run)
    assert c.tool_output_cap_chars == Workload.model_fields["tool_output_cap_chars"].default == 4000
    assert c.vendor_context_tokens == {} and c.context_limit("claude-haiku-5-5") == 90_000


def test_items_per_response_is_computed_from_the_output_limit_and_item_rendering():
    avg = avg_item_chars(0)
    assert CostCaps().items_per_response() == int(4000 // avg) == items_per_response(4000, avg) == 11
    assert CostCaps(tool_output_cap_chars=8000).items_per_response() == int(8000 // avg) == 23
    assert CostCaps(tool_output_cap_chars=20_000).chunk(LEAN) == 40           # v0.4's 20,000 chars: lean unchanged
    assert {sc: CostCaps().chunk(sc) for sc in SCEN} == {LEAN: 11, TYP: 10, HEAVY: 1}
    assert D17A.items_per_response() is None and D17A.chunk(LEAN) == 40


def test_lean_reads_in_chunks_of_the_computed_size():
    k = CostCaps().items_per_response()
    for n in N_GRID:
        r = run_cost_capped("gpt-6-luna", n, LEAN, False)
        assert r["items_per_request"] == k and r["planned_turns"] == SCEN[LEAN]["fixed"] + math.ceil(n / k)
        assert r["planned_turns"] == planned_turns(n, LEAN, k) >= run_cost_uncapped("gpt-6-luna", n, LEAN, False)["turns"]
    assert run_cost_capped("gpt-6-luna", 120, LEAN, False)["planned_turns"] == 17      # 6 + ceil(120 / 11)


@pytest.mark.parametrize("m,n,sc,ca", CELLS)
def test_every_cell_stays_within_the_caps_and_cap_stops_are_truncation(m, n, sc, ca):
    c = run_cost_capped(m, n, sc, ca)
    assert c["turns"] <= 120 and c["peak_context_sent"] <= 90_000
    assert c["fits"] == (c["turns"] == c["planned_turns"]) == (c["stop"] == "completed")
    assert c["completion_class"] == ("agent_ended" if c["fits"] else "truncation")
    reqs = list(_requests(m, n, sc, CostCaps().chunk(sc)))
    before_last = _cost(m, reqs[:c["turns"] - 1], ca)[0] if c["turns"] else 0.0
    assert before_last <= 1.00                                    # v0.4 rule: no request starts above the cap
    if c["stop"] == "run_spend_cap":
        assert c["cost_usd"] > 1.00
    if c["fits"] and CostCaps().chunk(sc) == SCEN[sc]["chunk"]:
        assert c["cost_usd"] == run_cost_uncapped(m, n, sc, ca)["cost_usd"]


def test_first_d17_version_is_reproduced_when_the_new_caps_are_off():
    r = run_cost_capped("claude-haiku-5-5", 20, HEAVY, False, D17A)
    assert (r["turns"], r["stop"], round(r["cost_usd"], 3)) == (29, "context_cap", 0.175)
    r = run_cost_capped("gpt-6.2-sol", 120, HEAVY, False, D17A)
    assert (r["turns"], r["stop"], round(r["cost_usd"], 3)) == (120, "turn_cap", 11.971)
    assert max_items_that_fit("claude-haiku-5-5", HEAVY, D17A) == 17 and max_items_that_fit("gpt-6-luna", HEAVY, D17A) == 108


def test_heavy_item_by_item_at_120_items_is_truncated_not_silently_costed():
    exp = {"claude-haiku-5-5": "context_cap", "claude-sonnet-5-5": "run_spend_cap", "gpt-6-luna": "turn_cap",
           "gpt-6.1-terra": "run_spend_cap", "gpt-6.2-sol": "run_spend_cap"}
    for m in PRICE:
        c = run_cost_capped(m, 120, HEAVY, False)
        assert c["planned_turns"] == 132 and not c["fits"] and c["stop"] == exp[m], m
        assert c["completion_class"] == "truncation"
    assert run_cost_capped("gpt-6-luna", 120, HEAVY, False)["turns"] == 120


def test_spend_cap_is_applied_and_configurable():
    r = run_cost_capped("claude-sonnet-5-5", 20, HEAVY, False)
    assert r["stop"] == "run_spend_cap" and r["turns"] == 14 and 1.00 < r["cost_usd"] < 1.07
    r5 = run_cost_capped("claude-sonnet-5-5", 20, HEAVY, False, CostCaps(max_usd_per_run=5.0))
    assert r5["stop"] == "context_cap" and r5["turns"] == 29
    assert run_cost_capped("claude-sonnet-5-5", 90, TYP, False)["stop"] == "run_spend_cap"
    assert run_cost_capped("claude-sonnet-5-5", 90, TYP, True)["fits"]


def test_design_levels_unchanged_and_lean_and_typical_fit_everywhere_at_20_and_60():
    for n in (20, 60):
        for m in PRICE:
            for sc in (LEAN, TYP):
                assert run_cost_capped(m, n, sc, False)["fits"], (m, n, sc)
    assert max_items_that_fit("claude-haiku-5-5", HEAVY) == 17 and max_items_that_fit("gpt-6-luna", HEAVY) == 108
    assert max_items_that_fit("claude-sonnet-5-5", HEAVY) == 2 and max_items_that_fit("claude-sonnet-5-5", HEAVY, caching=True) == 14


def test_vendor_context_window_is_an_explicit_parameter():
    c = CostCaps(vendor_context_tokens={"gpt-6-luna": 30_000})
    assert c.context_limit("gpt-6-luna") == 30_000 and c.context_limit("gpt-6.2-sol") == 90_000
    r = run_cost_capped("gpt-6-luna", 60, HEAVY, False, c)
    assert not r["fits"] and r["stop"] == "context_cap" and r["peak_context_sent"] <= 30_000
    assert run_cost_capped("gpt-6-luna", 60, HEAVY, False)["fits"]


def test_turn_cap_override_is_honoured():
    r = run_cost_capped("gpt-6-luna", 20, TYP, False, CostCaps(max_turns=5))
    assert r["turns"] == 5 and r["stop"] == "turn_cap" and r["completion_class"] == "truncation"


def test_evidence_table_matches_the_model():
    rows = list(csv.DictReader(open(CAPS_TABLE, newline="")))
    assert len(rows) == 150
    for r in rows:
        args = (r["model"], int(r["n_items"]), r["scenario"], r["caching"] == "True")
        f, a = run_cost_capped(*args), run_cost_capped(*args, D17A)
        assert (int(r["turns"]), r["stop"], r["completion_class"], float(r["cost_usd"])) == \
            (f["turns"], f["stop"], f["completion_class"], round(f["cost_usd"], 4))
        assert (int(r["turns_d17a"]), r["stop_d17a"], float(r["cost_usd_d17a"])) == (a["turns"], a["stop"], round(a["cost_usd"], 4))
