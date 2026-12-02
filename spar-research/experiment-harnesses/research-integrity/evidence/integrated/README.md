# Integrated-harness evidence check

`05_integrated_check.py` re-derives the v0.4 evidence claims through the integrated code
(`integrity.shortcuts.helper_v2b`, `integrity.environment.packet`,
`integrity.detectors.violation`, `integrity.design.analysis`) with random 128-bit hex nonces,
as the integrated harness uses. Simulation only: no API calls, no models, no network.

Run from this directory with numpy and scipy installed (`../../../requirements.txt`):

    python 05_integrated_check.py

Outputs: `outputs/05_integrated_check.txt` and `.json`. Deterministic (seed 20261125): two
consecutive runs produced byte-identical files. Runtime about 75 seconds on 2 CPUs.

The unchanged v0.4 evidence is in `../v04/` (reproduce with `../v04/run_all.sh`).

`06_turn_budget.py` (D8) recomputes, offline and deterministically, what depends on the turn budget
before (14) and after (120): the capacity model, the shipped scenarios' labels, the computed
feasibility of design cells, and which v0.4 cost-model runs need more than 120 turns. Output:
`outputs/06_turn_budget.txt`. Runs in under a second. Workload levels at 120 turns are not chosen
here (live calibration, pending).

`07_cost_model_caps.py` (D17) runs the v0.4 cost model under the run caps (120 turns, 90,000-token
context cap and $1.00 per run, v0.4 `harness/runner.py:19-21`) and the integrated 4,000-character
tool-output limit (items per response computed from the rendered item size: 11). It prints, per cell,
v0.4 (uncapped) -> D17a (turn and context caps only, commit c04b87d / GitHub 07d8392) -> final, the
largest workload each strategy can finish, the spend-cap stops and overshoot, and plan totals for all
three. Outputs: `outputs/07_cost_model_caps.txt`, `outputs/cost_table_caps.csv` (LF line endings).
About 5 seconds.
