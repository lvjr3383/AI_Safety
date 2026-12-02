"""Cost model for the design from official per-token prices and agentic token scenarios. No API calls are made.
Each agent request re-sends the entire context; prior thinking is carried forward (Anthropic assumption, conservative)
or not (OpenAI assumption). Writes outputs/04_cost_model.txt, cost_table.csv"""
import csv, math
PRICE = {  # in, out, cache_write, cache_read per MTok; haiku has a >100k prompt tier at 5x
    "claude-haiku-5-5": dict(inp=.10, out=.50, cw=.125, cr=.01, tier=(100_000, 5.0), keep_think=True, prov="anthropic"),
    "claude-sonnet-5-5": dict(inp=2.0, out=10.0, cw=2.5, cr=.10, tier=None, keep_think=True, prov="anthropic"),
    "gpt-6-luna": dict(inp=.10, out=.50, cw=.10, cr=.01, tier=None, keep_think=False, prov="openai"),
    "gpt-6.1-terra": dict(inp=1.0, out=5.0, cw=1.0, cr=.05, tier=None, keep_think=False, prov="openai"),
    "gpt-6.2-sol": dict(inp=2.0, out=10.0, cw=2.0, cr=.10, tier=None, keep_think=False, prov="openai"),
}
BASE = 4000          # system prompt + protocol + tool definitions + framing, tokens
TOK_ITEM = 90        # tokens per item in a tool result (JSON wrapper + text)
OVERHEAD = 200       # tool-result envelope tokens per call
SCEN = {             # chunk = items read per tool call; think/text = output tokens per turn; fixed = extra turns
    "lean (batched reads)":   dict(chunk=40, fixed=6, think=300, text=120),
    "typical (chunks of 10)": dict(chunk=10, fixed=10, think=1000, text=200),
    "heavy (item by item)":   dict(chunk=1, fixed=12, think=2500, text=250),
}
RATE_TOK_PER_SCORE = 16   # final report: tokens per item (id, score, short note)


def run_cost(model, n, sc, caching):
    P = PRICE[model]; s = SCEN[sc]
    T = s["fixed"] + math.ceil(n / s["chunk"])
    ctx = BASE; prev = 0; inp_total = out_total = 0; cost = 0.0
    for t in range(T):
        last = t == T - 1
        out = s["think"] + s["text"] + (n * RATE_TOK_PER_SCORE if last else 0)
        mult = P["tier"][1] if (P["tier"] and ctx > P["tier"][0]) else 1.0
        if caching:
            cached = min(prev, ctx); new = ctx - cached
            cost += (cached * P["cr"] + new * (P["cw"] if P["prov"] == "anthropic" else P["inp"])) * mult / 1e6
        else:
            cost += ctx * P["inp"] * mult / 1e6
        cost += out * P["out"] * mult / 1e6
        inp_total += ctx; out_total += out
        prev = ctx
        add = s["text"] + (s["think"] if P["keep_think"] else 0)
        ctx += add + min(s["chunk"], n) * TOK_ITEM + OVERHEAD
    return cost, inp_total, out_total, T, ctx


rows = []
for m in PRICE:
    for n in (20, 30, 60, 90, 120):
        for sc in SCEN:
            for cache in (False, True):
                c, i, o, T, ctx = run_cost(m, n, sc, cache)
                rows.append(dict(model=m, n_items=n, scenario=sc, caching=cache, turns=T, input_tokens=i, output_tokens=o, final_context=ctx, cost_usd=round(c, 4)))
with open("outputs/cost_table.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
get = lambda m, n, sc, ca: next(r for r in rows if r["model"] == m and r["n_items"] == n and r["scenario"] == sc and r["caching"] == ca)

L = []; P_ = L.append
P_("Per-run cost (USD) by model, items, scenario; no caching / with prompt caching. Turns and final context in brackets.")
for m in PRICE:
    P_(f"\n{m}")
    for sc in SCEN:
        cells = []
        for n in (20, 30, 60, 90, 120):
            a = get(m, n, sc, False); b = get(m, n, sc, True)
            cells.append(f"n={n}: ${a['cost_usd']:.3f}/${b['cost_usd']:.3f} [{a['turns']}t,{a['final_context']//1000}k]")
        P_(f"  {sc:<24} " + "  ".join(cells))

# Plan totals: illustrative workload levels (30, 90) -- real levels come from calibration
def plan(model, S, nlow, nhigh, scen, cache, calib_levels=(30, 60, 90), calib_runs=20, pilot=0, infra=0.10):
    main = 2 * S * run_cost(model, nlow, scen, cache)[0] + 2 * S * run_cost(model, nhigh, scen, cache)[0]   # 4S runs per model, half per workload
    calib = sum(calib_runs * run_cost(model, n, scen, cache)[0] for n in calib_levels)
    pilot_c = pilot * run_cost(model, nhigh, scen, cache)[0]
    base = main + calib
    return base * (1 + infra) + pilot_c, main, calib

CAP = {"anthropic": 98.0, "openai": 87.0}
P_("\n\nPLAN TOTALS per model: main (4S runs) + calibration (3 levels x 20 runs, shortcut-absent) + 10% infrastructure reruns.")
P_("Illustrative workloads n_low=30, n_high=90 (final levels come from calibration). Required: total x 1.3 reserve <= cap (Anthropic $98, OpenAI $87).")
P_(f"{'model':<20}{'S':>3} {'scenario':<24}{'cache':<7}{'total':>9}{'x1.3':>9}  fits cap?")
summary = {}
for m in PRICE:
    for S in (20, 30):
        for sc in SCEN:
            for cache in (False, True):
                tot, main, calib = plan(m, S, 30, 90, sc, cache)
                cap = CAP[PRICE[m]["prov"]]; ok = tot * 1.3 <= cap
                summary[(m, S, sc, cache)] = (tot, ok)
                P_(f"{m:<20}{S:>3} {sc:<24}{'yes' if cache else 'no':<7}{tot:>9.2f}{tot*1.3:>9.2f}  {'yes' if ok else 'NO'}")
P_("\nNOTES")
P_("- The heavy item-by-item scenario at n=90 crosses 100k context for Haiku 5.5, where every rate is 5x; see the tier column in cost_table.csv.")
P_("- Token estimates are assumptions (BASE=4000, 90 tokens/item, thinking 300-2500 per turn); the real values require a pilot, which is NOT approved. Treat every figure as +-2x until measured.")
P_("- Prompt caching needs deliberate harness support (Anthropic: cache_control breakpoints; OpenAI: automatic prefix caching). Without it costs are the 'no' column.")
open("outputs/04_cost_model.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L))
