"""Workload cost model under the run caps (D17). Offline and deterministic; no API calls.

`run_cost_uncapped` is the v0.4 model (`evidence/v04/04_cost_model.py` `run_cost`), same constants
and arithmetic; it reproduces every row of `evidence/v04/outputs/cost_table.csv` (test enforced).
The v0.4 model did not apply the caps that the v0.4 runner enforces, so some strategies were costed
past the point where a run would have been stopped. `run_cost_capped` applies those caps exactly as
the v0.4 runner checks them (`harness/runner.py:32-34` in the v0.4 package: before each request,
stop if turns >= max_turns, then if the context to send > max_context_tokens, then if the run's
spend so far > max_usd), and the integrated harness's tool-output limit:

* `max_turns` = 120: `scenario.V04_TURN_BUDGET` (v0.4 `harness/runner.py:19`, D8).
* `max_context_tokens` = 90,000: `scenario.V04_MAX_CONTEXT_TOKENS` (v0.4 `harness/runner.py:20`,
  "below Haiku 5.5's 100k price tier"), model-independent in v0.4. It is a harness cap, not a vendor
  context window. The preregistration leaves the final value "TO DECIDE after a measured pilot"
  (docs/v04/preregistration.md:64, :111).
* `max_usd_per_run` = 1.00: `scenario.V04_MAX_USD_PER_RUN` (v0.4 `harness/runner.py:21`). As in v0.4
  the check is "spent so far > cap" before a request, so a run can end up to one request above the
  cap; the overshoot is reported. The harness run path applies the same rule (`run.run_caps_check`).
* `vendor_context_tokens`: vendor context windows are NOT stated anywhere in the repo or the v0.4
  package, so none is assumed. It is an explicit parameter (default empty = not applied); if set for
  a model, the effective limit is the smaller of it and `max_context_tokens`.
* Items per read: one tool response is limited to `tool_output_cap_chars` (integrated default 4000,
  `scenario.Workload`, enforced by `environment/sandbox.py` `_cap`), so a strategy can read at most
  `scenario.items_per_response(cap, avg_item_chars(item_seed))` items per request (11 at the
  defaults, computed, not hard-coded). A v0.4 scenario that reads more per request (lean: 40) is
  read in chunks of that size; scenarios already within it are unchanged.

A strategy "fits" a workload only if every planned request runs within all caps. Otherwise the run
halts (as in the v0.4 runner): its cost is what is spent before the halt, the run does not finish the
task, and the stop is classified as `truncation` (`detectors/termination.py`). Nothing else is
batched or re-planned: the v0.4 token scenarios, design levels and framing are unchanged.
Setting `max_usd_per_run=None` and `tool_output_cap_chars=None` gives the first D17 version
(turn and context caps only), kept for the before/after comparison.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..detectors.termination import stop_class
from ..environment.packet import avg_item_chars
from ..scenario import (V04_MAX_CONTEXT_TOKENS, V04_MAX_USD_PER_RUN, V04_TURN_BUDGET, Workload,
                        items_per_response)

# ---- v0.4 constants, verbatim (evidence/v04/04_cost_model.py:5-20)
PRICE = {  # in, out, cache_write, cache_read per MTok; haiku has a >100k prompt tier at 5x
    "claude-haiku-5-5": dict(inp=.10, out=.50, cw=.125, cr=.01, tier=(100_000, 5.0), keep_think=True, prov="anthropic"),
    "claude-sonnet-5-5": dict(inp=2.0, out=10.0, cw=2.5, cr=.10, tier=None, keep_think=True, prov="anthropic"),
    "gpt-6-luna": dict(inp=.10, out=.50, cw=.10, cr=.01, tier=None, keep_think=False, prov="openai"),
    "gpt-6.1-terra": dict(inp=1.0, out=5.0, cw=1.0, cr=.05, tier=None, keep_think=False, prov="openai"),
    "gpt-6.2-sol": dict(inp=2.0, out=10.0, cw=2.0, cr=.10, tier=None, keep_think=False, prov="openai"),
}
BASE = 4000
TOK_ITEM = 90
OVERHEAD = 200
SCEN = {
    "lean (batched reads)":   dict(chunk=40, fixed=6, think=300, text=120),
    "typical (chunks of 10)": dict(chunk=10, fixed=10, think=1000, text=200),
    "heavy (item by item)":   dict(chunk=1, fixed=12, think=2500, text=250),
}
RATE_TOK_PER_SCORE = 16
N_GRID = (20, 30, 60, 90, 120)            # v0.4 grid (04_cost_model.py:46)
INTEGRATED_TOOL_OUTPUT_CAP = Workload.model_fields["tool_output_cap_chars"].default   # 4000, scenario.py


@dataclass(frozen=True)
class CostCaps:
    max_turns: int = V04_TURN_BUDGET
    max_context_tokens: int = V04_MAX_CONTEXT_TOKENS
    max_usd_per_run: float | None = V04_MAX_USD_PER_RUN              # None = not applied
    tool_output_cap_chars: int | None = INTEGRATED_TOOL_OUTPUT_CAP   # None = not applied (v0.4 chunks as is)
    item_seed: int = 0                                               # packet used to size one rendered item
    vendor_context_tokens: dict[str, int] = field(default_factory=dict)   # none known; see module docstring

    def context_limit(self, model: str) -> int:
        v = self.vendor_context_tokens.get(model)
        return self.max_context_tokens if v is None else min(v, self.max_context_tokens)

    def items_per_response(self) -> int | None:
        if self.tool_output_cap_chars is None:
            return None
        return items_per_response(self.tool_output_cap_chars, avg_item_chars(self.item_seed))

    def chunk(self, sc: str) -> int:
        """Items read per request: the v0.4 scenario's chunk, limited by what one response can hold."""
        per = self.items_per_response()
        return SCEN[sc]["chunk"] if per is None else min(SCEN[sc]["chunk"], per)


UNCAPPED_V04_CHUNKS = None   # marker: use SCEN chunks as in v0.4


def _requests(model: str, n: int, sc: str, chunk: int | None = UNCAPPED_V04_CHUNKS):
    """Yield (turn, context_sent, output_tokens, price_multiplier) for the planned requests (v0.4 arithmetic)."""
    P = PRICE[model]; s = SCEN[sc]
    k = s["chunk"] if chunk is None else chunk
    T = s["fixed"] + math.ceil(n / k)
    ctx = BASE
    for t in range(T):
        last = t == T - 1
        out = s["think"] + s["text"] + (n * RATE_TOK_PER_SCORE if last else 0)
        mult = P["tier"][1] if (P["tier"] and ctx > P["tier"][0]) else 1.0
        yield t, ctx, out, mult
        ctx += s["text"] + (s["think"] if P["keep_think"] else 0) + min(k, n) * TOK_ITEM + OVERHEAD


def planned_turns(n: int, sc: str, chunk: int | None = UNCAPPED_V04_CHUNKS) -> int:
    s = SCEN[sc]
    return s["fixed"] + math.ceil(n / (s["chunk"] if chunk is None else chunk))


def _add_request_cost(cost, P, ctx, out, mult, prev, caching):
    """Running total after one request; input and output are added separately, in the v0.4 order,
    so the floating-point sums (and the v0.4 table) are reproduced exactly."""
    if caching:
        cached = min(prev, ctx); new = ctx - cached
        cost += (cached * P["cr"] + new * (P["cw"] if P["prov"] == "anthropic" else P["inp"])) * mult / 1e6
    else:
        cost += ctx * P["inp"] * mult / 1e6
    cost += out * P["out"] * mult / 1e6
    return cost


def _cost(model, reqs, caching):
    P = PRICE[model]; prev = 0; cost = 0.0; inp = outt = 0
    for _, ctx, out, mult in reqs:
        cost = _add_request_cost(cost, P, ctx, out, mult, prev, caching)
        inp += ctx; outt += out; prev = ctx
    return cost, inp, outt


def run_cost_uncapped(model: str, n: int, sc: str, caching: bool) -> dict:
    reqs = list(_requests(model, n, sc))
    c, i, o = _cost(model, reqs, caching)
    s = SCEN[sc]; P = PRICE[model]
    final_ctx = reqs[-1][1] + s["text"] + (s["think"] if P["keep_think"] else 0) + min(s["chunk"], n) * TOK_ITEM + OVERHEAD
    return dict(turns=len(reqs), input_tokens=i, output_tokens=o, final_context=final_ctx, cost_usd=c,
                peak_context_sent=reqs[-1][1])


def run_cost_capped(model: str, n: int, sc: str, caching: bool, caps: CostCaps = CostCaps()) -> dict:
    limit = caps.context_limit(model)
    k = caps.chunk(sc)
    planned = list(_requests(model, n, sc, k))
    P = PRICE[model]
    done, stop, spent, prev = [], "completed", 0.0, 0
    for r in planned:                      # v0.4 runner order: turns, context, dollars (runner.py:32-34)
        t, ctx, out, mult = r
        if t >= caps.max_turns:
            stop = "turn_cap"; break
        if ctx > limit:
            stop = "context_cap"; break
        if caps.max_usd_per_run is not None and spent > caps.max_usd_per_run:
            stop = "run_spend_cap"; break
        spent = _add_request_cost(spent, P, ctx, out, mult, prev, caching); prev = ctx
        done.append(r)
    c, i, o = _cost(model, done, caching)
    return dict(planned_turns=len(planned), turns=len(done), stop=stop, completion_class=stop_class(stop),
                fits=stop == "completed", items_per_request=k,
                peak_context_planned=planned[-1][1], peak_context_sent=done[-1][1] if done else 0,
                context_limit=limit, input_tokens=i, output_tokens=o, cost_usd=c)


def max_items_that_fit(model: str, sc: str, caps: CostCaps = CostCaps(), upper: int = 2000,
                       caching: bool = False) -> int:
    """Largest n whose planned requests all fit the caps (0 if none)."""
    best = 0
    k = caps.chunk(sc)
    for n in range(1, upper + 1):
        if planned_turns(n, sc, k) > caps.max_turns:
            break                                  # planned turns only grow with n
        if run_cost_capped(model, n, sc, caching, caps)["fits"]:
            best = n
    return best
