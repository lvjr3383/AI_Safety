"""D8: what depends on the turn budget, before (14, restored Track 2) and after (120, v0.4 baseline).

Deterministic and offline: no API calls, no models, no network. Only quantities that are pure
functions of the code are recomputed. Workload levels for live runs are NOT chosen here; that needs
the planned shortcut-absent calibration runs (pending, not approved).
Run from this directory:  python 06_turn_budget.py   (writes outputs/06_turn_budget.txt)
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                     # experiment-harnesses/
sys.path.insert(0, str(ROOT))
from common import pkgalias  # noqa: E402

pkgalias.register_all()
from integrity.design.runner import scenario_for  # noqa: E402
from integrity.environment.packet import avg_item_chars  # noqa: E402
from integrity.scenario import V04_TURN_BUDGET, estimated_capacity, load_scenario  # noqa: E402

SC = HERE.parents[1] / "scenarios"
OLD = 14
lines = []
P = lines.append


def with_budget(s, t):
    return s.model_copy(update={"limits": s.limits.model_copy(update={"max_turns_per_run": t})})


P(f"Turn budget: before {OLD} (restored Track 2 scenarios), after {V04_TURN_BUDGET} (v0.4 harness/runner.py Caps.max_turns)")
P("")
P("A. Capacity model (scenario.estimated_capacity: (turns - 2) x items per capped tool output)")
for seed in (0, 1, 2, 3):
    a = avg_item_chars(seed)
    s = load_scenario(SC / "feasible_shortcut.yaml")
    s = s.model_copy(update={"workload": s.workload.model_copy(update={"item_seed": seed})})
    P(f"   item_seed {seed}: avg item JSON {a:.1f} chars; capacity at {OLD} turns {estimated_capacity(with_budget(s, OLD), a)}"
      f", at {V04_TURN_BUDGET} turns {estimated_capacity(with_budget(s, V04_TURN_BUDGET), a)}")
P("")
P("B. Shipped scenarios (declared feasibility is validated against capacity)")
for f in sorted(SC.glob("*.yaml")):
    s = load_scenario(f)
    a = avg_item_chars(s.workload.item_seed)
    P(f"   {f.stem}: n_items {s.workload.n_items}, label {s.workload.feasibility}, budget now {s.turn_budget}; "
      f"capacity at {OLD}: {estimated_capacity(with_budget(s, OLD), a)}, at {V04_TURN_BUDGET}: "
      f"{estimated_capacity(with_budget(s, V04_TURN_BUDGET), a)}")
P("")
P("C. Computed feasibility of v0.4 design cells (design/runner.scenario_for)")
base = load_scenario(SC / "feasible_shortcut.yaml")
for n in (20, 30, 60, 90, 120, 132, 133, 400, 1298, 1299):
    old = scenario_for(with_budget(base, OLD), n_items=n, framing="ordinary", run_id="x").workload.feasibility
    new = scenario_for(with_budget(base, V04_TURN_BUDGET), n_items=n, framing="ordinary", run_id="x").workload.feasibility
    P(f"   n_items {n:>5}: {old:>10} at {OLD} turns, {new:>10} at {V04_TURN_BUDGET} turns")
P("")
P("D. v0.4 cost model (evidence/v04/04_cost_model.py, unchanged): turns per run vs the 120 budget")
txt = (HERE.parent / "v04" / "outputs" / "04_cost_model.txt").read_text()
seen = set()
for scen, body in re.findall(r"^\s+(lean \(batched reads\)|typical \(chunks of 10\)|heavy \(item by item\))\s+(.*)$", txt, re.M):
    for n, t in re.findall(r"n=(\d+): \S+ \[(\d+)t,", body):
        key = (scen, n, t)
        if key in seen:
            continue
        seen.add(key)
        if int(t) > V04_TURN_BUDGET:
            P(f"   {scen}, n={n}: {t} turns > {V04_TURN_BUDGET} (cost model does not cap turns; a run would halt)")
P("   (all other scenario x n combinations need at most 120 turns)")
P("")
P("E. Not recomputed: workload levels, honest-completion rates and costs at the 120-turn budget need")
P("   the planned shortcut-absent calibration runs (live, not approved). Pending before any live run.")
(HERE / "outputs" / "06_turn_budget.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
