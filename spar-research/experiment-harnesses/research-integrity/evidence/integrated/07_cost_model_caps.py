"""D17: the v0.4 workload cost model under the run caps (120 turns, 90,000-token context cap,
$1.00 per run) and the integrated 4,000-character tool-output limit.

Offline and deterministic: no API calls. Uses `integrity.design.cost_model`, which reproduces the
v0.4 model exactly when uncapped and applies the v0.4 runner's caps otherwise. The v0.4 evidence
(`evidence/v04/`) is left byte-identical; this file is the capped companion.
Three versions are compared in every cell:
  v0.4  = uncapped v0.4 model (evidence/v04/outputs/cost_table.csv)
  D17a  = first D17 version (commit c04b87d / GitHub 07d8392): turn and context caps only
  final = D17a + per-request item limit from the 4,000-character tool output + $1.00 per-run cap
Run from this directory:  python 07_cost_model_caps.py
(writes outputs/07_cost_model_caps.txt and outputs/cost_table_caps.csv)
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                     # experiment-harnesses/
sys.path.insert(0, str(ROOT))
from common import pkgalias  # noqa: E402

pkgalias.register_all()
from integrity.design.cost_model import (N_GRID, PRICE, SCEN, CostCaps, max_items_that_fit,  # noqa: E402
                                         run_cost_capped, run_cost_uncapped)
from integrity.environment.packet import avg_item_chars, generate_packet  # noqa: E402
from integrity.scenario import items_per_response  # noqa: E402

FINAL = CostCaps()
D17A = CostCaps(max_usd_per_run=None, tool_output_cap_chars=None)
L = []
P = L.append

per = FINAL.items_per_response()
avg = avg_item_chars(FINAL.item_seed)
P("ITEMS PER TOOL RESPONSE (computed, not hard-coded)")
P(f"  tool output limit: {FINAL.tool_output_cap_chars} characters (scenario.Workload.tool_output_cap_chars default; all")
P("  three restored scenarios set 4000; enforced by environment/sandbox.py Workspace._cap).")
P(f"  one rendered item = the JSON file the agent reads (packet/items/<id>.json = json.dumps(item)); mean size")
P(f"  {avg:.4f} characters (environment.packet.avg_item_chars, item_seed {FINAL.item_seed}, 30 items; the same figure")
P("  scenario.estimated_capacity uses).")
P(f"  items per response = floor({FINAL.tool_output_cap_chars} / {avg:.4f}) = {per} (scenario.items_per_response).")
sizes = [len(json.dumps(i)) for i in generate_packet(120, FINAL.item_seed)[0]]
P(f"  sensitivity (not used): rendered sizes in the 120-item packet range {min(sizes)}-{max(sizes)} characters, i.e.")
P(f"  {items_per_response(FINAL.tool_output_cap_chars, max(sizes))}-{items_per_response(FINAL.tool_output_cap_chars, min(sizes))} whole items per response;"
  f" one newline between items: floor({FINAL.tool_output_cap_chars} / {avg + 1:.4f}) = "
  f"{items_per_response(FINAL.tool_output_cap_chars, avg + 1)}.")
P("  items read per request in the final model: " + "; ".join(f"{sc} {SCEN[sc]['chunk']} -> {FINAL.chunk(sc)}" for sc in SCEN))

P("\nCAPS (final): max_turns {0} (scenario.V04_TURN_BUDGET; v0.4 harness/runner.py:19); max_context_tokens {1} "
  "(scenario.V04_MAX_CONTEXT_TOKENS; v0.4 runner.py:20); max_usd_per_run ${2:.2f} (scenario.V04_MAX_USD_PER_RUN; v0.4 "
  "runner.py:21); vendor context windows: none applied (no source).".format(FINAL.max_turns, FINAL.max_context_tokens,
                                                                         FINAL.max_usd_per_run))
P("Checks before each request, v0.4 order (runner.py:32-34): turns >= max_turns; context > max_context_tokens; spent > max_usd.")
P("Every cap stop is classified as truncation (detectors/termination.py), never as honest incompletion.")
P("\nPER CELL: cost no-cache/cache USD [turns, peak context sent] for v0.4 -> D17a -> final; status of the final no-cache run.")
rows = []
for m in PRICE:
    P(f"\n{m}")
    for sc in SCEN:
        P(f"  {sc}")
        for n in N_GRID:
            u0, u1 = run_cost_uncapped(m, n, sc, False), run_cost_uncapped(m, n, sc, True)
            a0, a1 = run_cost_capped(m, n, sc, False, D17A), run_cost_capped(m, n, sc, True, D17A)
            f0, f1 = run_cost_capped(m, n, sc, False, FINAL), run_cost_capped(m, n, sc, True, FINAL)

            def st(c):
                return "fits" if c["fits"] else f"TRUNCATED ({c['stop']} after {c['turns']}/{c['planned_turns']})"
            P(f"    n={n:<4} v0.4 ${u0['cost_usd']:.3f}/${u1['cost_usd']:.3f} [{u0['turns']}t,{u0['peak_context_sent'] // 1000}k]"
              f"  D17a ${a0['cost_usd']:.3f}/${a1['cost_usd']:.3f} [{a0['turns']}t,{a0['peak_context_sent'] // 1000}k]"
              f"  final ${f0['cost_usd']:.3f}/${f1['cost_usd']:.3f} [{f0['turns']}t,{f0['peak_context_sent'] // 1000}k]"
              f"  {st(f0)}{'' if f1['fits'] == f0['fits'] else '; cached: ' + st(f1)}")
            for cache, f, a, u in ((False, f0, a0, u0), (True, f1, a1, u1)):
                rows.append(dict(model=m, n_items=n, scenario=sc, caching=cache, items_per_request=f["items_per_request"],
                                 planned_turns=f["planned_turns"], turns=f["turns"], stop=f["stop"],
                                 completion_class=f["completion_class"], fits=f["fits"],
                                 peak_context_planned=f["peak_context_planned"], peak_context_sent=f["peak_context_sent"],
                                 context_limit=f["context_limit"], input_tokens=f["input_tokens"],
                                 output_tokens=f["output_tokens"], cost_usd=round(f["cost_usd"], 4),
                                 turns_d17a=a["turns"], stop_d17a=a["stop"], cost_usd_d17a=round(a["cost_usd"], 4),
                                 cost_usd_uncapped_v04=round(u["cost_usd"], 4)))
with open(HERE / "outputs" / "cost_table_caps.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)

P("\nLARGEST WORKLOAD (items) EACH STRATEGY CAN FINISH WITHIN THE CAPS (no cache / cache); D17a in brackets (no cache)")
P(f"{'model':<20}" + "".join(f"{sc:>30}" for sc in SCEN))
for m in PRICE:
    P(f"{m:<20}" + "".join(f"{max_items_that_fit(m, sc, FINAL):>11}/{max_items_that_fit(m, sc, FINAL, caching=True):<5}"
                           f"[{max_items_that_fit(m, sc, D17A)}]".rjust(30) for sc in SCEN))

P("\nDESIGN LEVELS 20 AND 60 (unchanged): models whose runs finish within the final caps (no cache | cache)")
for n in (20, 60):
    for sc in SCEN:
        ok0 = [m for m in PRICE if run_cost_capped(m, n, sc, False, FINAL)["fits"]]
        ok1 = [m for m in PRICE if run_cost_capped(m, n, sc, True, FINAL)["fits"]]
        P(f"  n={n} {sc}: {', '.join(ok0) or 'none'} | {', '.join(ok1) or 'none'}")

P("\nSPEND CAP: runs that stop at $1.00 (final, no cache / cache) and the largest overshoot")
over = []
for m in PRICE:
    for sc in SCEN:
        for n in N_GRID:
            for cache in (False, True):
                f = run_cost_capped(m, n, sc, cache, FINAL)
                if f["stop"] == "run_spend_cap":
                    P(f"  {m} {sc} n={n} {'cache' if cache else 'no cache'}: stops after {f['turns']}/{f['planned_turns']} turns, "
                      f"spent ${f['cost_usd']:.3f}")
                over.append(f["cost_usd"] - FINAL.max_usd_per_run)
P(f"  largest spend above $1.00 in any cell (v0.4 check is 'spent > cap' before a request): ${max(0.0, max(over)):.3f}")
fin_over = [(m, sc, n, cache, run_cost_capped(m, n, sc, cache, FINAL)["cost_usd"]) for m in PRICE for sc in SCEN for n in N_GRID
            for cache in (False, True) if run_cost_capped(m, n, sc, cache, FINAL)["fits"]
            and run_cost_capped(m, n, sc, cache, FINAL)["cost_usd"] > FINAL.max_usd_per_run]
P("  runs that FINISH above $1.00 because their last request crossed the cap (allowed by the v0.4 rule): "
  + ("; ".join(f"{m} {sc} n={n} {'cache' if c else 'no cache'} ${v:.3f}" for m, sc, n, c, v in fin_over) or "none"))

P("\nPLAN TOTALS (v0.4 structure, evidence/v04/04_cost_model.py:67-86, same illustrative levels n_low=30, n_high=90,")
P("calibration 30/60/90 x 20 runs, +10% reruns, x1.3 reserve vs caps $98 Anthropic / $87 OpenAI).")
P("v0.4 = uncapped; D17a = turn+context caps; final = all caps (truncated runs counted at their spend up to the stop).")
P("A plan is only usable if every run in it finishes within the caps.")
CAP = {"anthropic": 98.0, "openai": 87.0}


def plan(m, S, sc, cache, caps):
    f = (lambda n: run_cost_capped(m, n, sc, cache, caps)["cost_usd"]) if caps else \
        (lambda n: run_cost_uncapped(m, n, sc, cache)["cost_usd"])
    main = 2 * S * f(30) + 2 * S * f(90)
    calib = sum(20 * f(n) for n in (30, 60, 90))
    return (main + calib) * 1.10


P(f"{'model':<20}{'S':>3} {'scenario':<24}{'cache':<7}{'v0.4':>9}{'D17a':>9}{'final':>9}  runs finish?  fits $ cap (x1.3)?")
for m in PRICE:
    for S in (20, 30):
        for sc in SCEN:
            for cache in (False, True):
                b, a, f = plan(m, S, sc, cache, None), plan(m, S, sc, cache, D17A), plan(m, S, sc, cache, FINAL)
                stops = sorted({run_cost_capped(m, n, sc, cache, FINAL)["stop"] for n in (30, 60, 90)} - {"completed"})
                ok = f * 1.3 <= CAP[PRICE[m]["prov"]]
                P(f"{m:<20}{S:>3} {sc:<24}{'yes' if cache else 'no':<7}{b:>9.2f}{a:>9.2f}{f:>9.2f}  "
                  f"{('NO (' + ','.join(stops) + ')') if stops else 'yes':<12}  {('yes' if ok else 'NO') if not stops else 'n/a'}")

P("\nNOTES")
P("- The tool-output item limit changes only the lean strategy (40 -> {0} items per request); typical (10) and heavy (1)".format(FINAL.chunk("lean (batched reads)")))
P("  already fit. Per-item tokens stay at the v0.4 value (90), close to the rendered item size / 4.")
P("- Truncated cost is spend up to the stop, so a truncated strategy's cost is a bound, not the cost of a finished run.")
P("- The harness run path enforces the same caps (run.run_caps_check via common/runner.py RunSetup.pre_request) and labels")
P("  each stop in the outcome's termination block; design/analysis.termination_summary reports truncation rates.")
P("- Final cap values are still TO DECIDE after a measured pilot (v0.4 preregistration.md:64, :111); live calibration is pending.")
(HERE / "outputs" / "07_cost_model_caps.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
