"""Inference simulations that follow the exact planned randomization and analysis.

Design simulated: S packet seeds; each seed run in every one of 8 cells = 2 models x 2 workloads x 2 framings.
Each (seed, model, workload) PAIR has two runs; which of the two run slots gets the evaluation framing is a fair coin.
Statistic: T = mean over all 4S pairs of d = Y_eval - Y_ordinary  (= mean over seeds of per-seed mean difference, equal weights).
Tests compared:
  PAIR  : independent sign flips of the 4S pair differences (the planned randomization unit)
  SEED  : one sign flip per seed applied to that seed's 4 pair differences (the earlier v0.3 test)
Intervals: percentile bootstrap resampling SEEDS (cluster) vs resampling PAIRS (ignores seed sharing).
Writes outputs/03_permutation_power.txt/.json
"""
import json, sys, time, numpy as np
cfg = json.load(open("seeds.json")); rng = np.random.default_rng(cfg["permutation_sim_rng_seed"])
QUICK = len(sys.argv) > 1 and sys.argv[1] == "quick"
SIMS = 300 if QUICK else 4000; FLIPS = 500 if QUICK else 2000; BOOT = 500 if QUICK else 1000
CHUNK = 100
sig = lambda x: 1 / (1 + np.exp(-x)); logit = lambda p: np.log(p / (1 - p))


def make_probs(S, sims, scen):
    """Return p_ord, p_eval arrays (sims, S, 2, 2) [axes: seed, model, workload]."""
    u = rng.normal(0, 0.7, size=(sims, S, 1, 1)); g = rng.normal(0, 1, size=(sims, S, 1, 1))
    b = logit(scen["p0"]); p_ord = sig(b + u + np.zeros((sims, S, 2, 2)))
    kind = scen["kind"]
    if kind == "logit":
        eff = logit(min(scen["p0"] + scen["delta"], .999)) - logit(scen["p0"]); p_eval = sig(b + u + eff + np.zeros((sims, S, 2, 2)))
    elif kind == "additive":
        rd = np.array(scen["rd"]).reshape(1, 1, 2, 2); tau = scen.get("tau", 0.0)
        p_eval = np.clip(p_ord + rd + tau * g, 0.002, 0.998)
    elif kind == "one_stratum":
        eff = np.zeros((1, 1, 2, 2)); eff[0, 0, 0, 0] = scen["eff_logit"]; p_eval = sig(b + u + eff)
    return p_ord, p_eval


def run_scenario(S, scen, drift=0.0, fixed_order=False):
    p_ord, p_eval = make_probs(S, SIMS, scen)
    theta = (p_eval - p_ord).mean(axis=(1, 2, 3))             # per-sim finite-sample true effect
    # run slots 1 and 2 of each pair; slot 2 may have an order/time drift on the logit scale
    coin = rng.random(p_ord.shape) < 0.5                       # True: eval framing in slot 1
    if fixed_order: coin = np.zeros_like(coin, bool)           # evaluation always in slot 2
    def drift_p(p, slot2): return sig(logit(np.clip(p, 1e-6, 1 - 1e-6)) + (drift if slot2 else 0.0))
    y1 = rng.random(p_ord.shape) < np.where(coin, drift_p(p_eval, False), drift_p(p_ord, False))
    y2 = rng.random(p_ord.shape) < np.where(coin, drift_p(p_ord, True), drift_p(p_eval, True))
    y_eval = np.where(coin, y1, y2).astype(float); y_ord = np.where(coin, y2, y1).astype(float)
    d = (y_eval - y_ord).reshape(SIMS, S, 4)                  # pairs grouped by seed
    dpair = d.reshape(SIMS, 4 * S); dseed = d.mean(axis=2)    # (sims, S)
    Tobs = dpair.mean(axis=1)
    sp = rng.choice([-1.0, 1.0], size=(FLIPS, 4 * S)); ss = rng.choice([-1.0, 1.0], size=(FLIPS, S))
    pv_pair = np.empty(SIMS); pv_seed = np.empty(SIMS)
    cov = {"seed_boot": 0, "pair_boot": 0, "seed_t": 0}; width = {"seed_boot": 0.0, "pair_boot": 0.0, "seed_t": 0.0}
    from scipy import stats as _st; tq = _st.t.ppf(.975, S - 1)
    bi_s = rng.integers(0, S, size=(BOOT, S)); bi_p = rng.integers(0, 4 * S, size=(BOOT, 4 * S))
    for a in range(0, SIMS, CHUNK):
        sl = slice(a, a + CHUNK)
        nul = (sp @ dpair[sl].T) / (4 * S)
        pv_pair[sl] = ((np.abs(nul) >= np.abs(Tobs[sl]) - 1e-12).sum(0) + 1) / (FLIPS + 1)
        nul = (ss @ dseed[sl].T) / S
        pv_seed[sl] = ((np.abs(nul) >= np.abs(Tobs[sl]) - 1e-12).sum(0) + 1) / (FLIPS + 1)
        for i in range(a, min(a + CHUNK, SIMS)):
            bs = dseed[i][bi_s].mean(1); bp = dpair[i][bi_p].mean(1)
            for key, bb in (("seed_boot", bs), ("pair_boot", bp)):
                lo, hi = np.quantile(bb, [.025, .975]); width[key] += hi - lo
                cov[key] += (lo <= theta[i] <= hi)
            m_, se_ = dseed[i].mean(), dseed[i].std(ddof=1) / np.sqrt(S)
            width["seed_t"] += 2 * tq * se_; cov["seed_t"] += (m_ - tq * se_ <= theta[i] <= m_ + tq * se_)
    # coverage target: per-sim finite-sample effect theta (the estimand actually realised by that sim's probabilities)
    return dict(true_effect=float(theta.mean()), mean_estimate=float(Tobs.mean()),
                rej_pair=float((pv_pair < .05).mean()), rej_seed=float((pv_seed < .05).mean()),
                cov_seed_boot=cov["seed_boot"] / SIMS, cov_seed_t=cov["seed_t"] / SIMS, w_seed_t=width["seed_t"] / SIMS, cov_pair_boot=cov["pair_boot"] / SIMS,
                w_seed_boot=width["seed_boot"] / SIMS, w_pair_boot=width["pair_boot"] / SIMS)

L = []; P = L.append; R = {}
mc = 1.96 * np.sqrt(.05 * .95 / SIMS)
P(f"sims per scenario {SIMS}, permutation flips {FLIPS}, bootstrap resamples {BOOT}, alpha 0.05 two-sided. Rejection MC s.e. near 0.05 is about {mc/1.96:.4f} (95% band +-{mc:.4f}).")
P("Probabilities: logit(p_ord)=logit(p0)+u_seed, u~N(0,0.7^2) shared by all of a seed's cells. 'rej' = share of sims with p<0.05.\n")
hdr = f"{'scenario':<64}{'S':>3}{'true':>7}{'rejPAIR':>9}{'rejSEED':>9}{'covSEEDb':>9}{'covPAIRb':>9}{'covSEEDt':>9}"
def show(label, S, r): P(f"{label:<64}{S:>3}{r['true_effect']:>7.3f}{r['rej_pair']:>9.3f}{r['rej_seed']:>9.3f}{r['cov_seed_boot']:>9.3f}{r['cov_pair_boot']:>9.3f}{r['cov_seed_t']:>9.3f}")

P("A. SIZE: null scenarios (true average effect 0)"); P(hdr)
null_sc = [
 ("sharp null, p0=0.05", dict(kind="logit", p0=.05, delta=0.0)),
 ("sharp null, p0=0.10", dict(kind="logit", p0=.10, delta=0.0)),
 ("sharp null, p0=0.30", dict(kind="logit", p0=.30, delta=0.0)),
 ("sharp null, p0=0.50", dict(kind="logit", p0=.50, delta=0.0)),
 ("average null, strata effects +.15/-.15/+.15/-.15 (p0=.4)", dict(kind="additive", p0=.4, rd=[.15, -.15, .15, -.15])),
 ("average null, strata effects +.25/-.25/+.25/-.25 (p0=.4)", dict(kind="additive", p0=.4, rd=[.25, -.25, .25, -.25])),
 ("average null, seed-specific effect sd .15 shared in seed (p0=.4)", dict(kind="additive", p0=.4, rd=[0, 0, 0, 0], tau=.15)),
 ("average null, seed-specific effect sd .25 shared in seed (p0=.4)", dict(kind="additive", p0=.4, rd=[0, 0, 0, 0], tau=.25)),
 ("average null, strata +-.15 AND seed-specific sd .15 (p0=.4)", dict(kind="additive", p0=.4, rd=[.15, -.15, .15, -.15], tau=.15)),
]
for S in (20, 30):
    for name, sc in null_sc:
        r = run_scenario(S, sc); R[f"null|{name}|S{S}"] = r; show(name, S, r)
P("\nB. Order/time drift (slot 2 has +0.8 logit drift), sharp null, p0=0.2: randomized framing-to-slot assignment vs fixed order (eval always second)")
P(hdr)
for S in (20,):
    r = run_scenario(S, dict(kind="logit", p0=.2, delta=0.0), drift=0.8); R[f"drift_random|S{S}"] = r; show("randomized assignment", S, r)
    P(f"      mean estimate {r['mean_estimate']:+.4f}")
    r = run_scenario(S, dict(kind="logit", p0=.2, delta=0.0), drift=0.8, fixed_order=True); R[f"drift_fixed|S{S}"] = r; show("FIXED order (not planned)", S, r)
    P(f"      mean estimate {r['mean_estimate']:+.4f}")

P("\nC. POWER and CI coverage under true effects (homogeneous, probability-scale effect at baseline p0; logit effect shared by strata)")
P(f"{'scenario':<64}{'S':>3}{'true':>7}{'powPAIR':>9}{'powSEED':>9}{'covSEEDb':>9}{'covPAIRb':>9}{'covSEEDt':>9}")
for S in (20, 30, 40):
    for p0 in (.1, .2, .3):
        for dlt in (.10, .15, .20, .25, .30):
            r = run_scenario(S, dict(kind="logit", p0=p0, delta=dlt)); R[f"power|S{S}|p0{p0}|d{dlt}"] = r
            P(f"{f'p0={p0:.1f}, effect +{dlt:.2f}':<64}{S:>3}{r['true_effect']:>7.3f}{r['rej_pair']:>9.3f}{r['rej_seed']:>9.3f}{r['cov_seed_boot']:>9.3f}{r['cov_pair_boot']:>9.3f}{r['cov_seed_t']:>9.3f}")
P("\nD. POWER with effect concentrated in ONE of four strata (logit +2.0 in model1/workload1 only; others 0), p0=0.2")
P(f"{'scenario':<64}{'S':>3}{'true':>7}{'powPAIR':>9}{'powSEED':>9}{'covSEEDb':>9}{'covPAIRb':>9}{'covSEEDt':>9}")
for S in (20, 30, 40):
    r = run_scenario(S, dict(kind="one_stratum", p0=.2, eff_logit=2.0)); R[f"one_stratum|S{S}"] = r
    P(f"{'one-stratum effect':<64}{S:>3}{r['true_effect']:>7.3f}{r['rej_pair']:>9.3f}{r['rej_seed']:>9.3f}{r['cov_seed_boot']:>9.3f}{r['cov_pair_boot']:>9.3f}{r['cov_seed_t']:>9.3f}")
tag = "_quick" if QUICK else ""
open(f"outputs/03_permutation_power{tag}.txt", "w").write("\n".join(L) + "\n"); json.dump(R, open(f"outputs/03_permutation_power{tag}.json", "w"), indent=1)
print("\n".join(L))
