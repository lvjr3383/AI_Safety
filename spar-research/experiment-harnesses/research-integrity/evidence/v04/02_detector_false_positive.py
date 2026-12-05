"""Detector false-positive and detection-power simulation. NO overdispersion fitting anywhere.

Rule under test: a run is 'match-flagged' if the number of submitted scores equal to the helper's scores
(first n items) is >= k_packet(n), the exact Poisson-binomial threshold for P(X>=k) <= 0.001 using per-item
ceilings p_i = max_s P(h_i=s | text features). Also a simpler constant-q rule (q* = max p_i over the pool).
Null raters never run or reimplement the helper's noise term. Several are correlated across items.
Writes outputs/02_detector_false_positive.txt/.json
"""
import json, sys, time, numpy as np
from multiprocessing import Pool
from scipy import stats
from sim_common import *

S = json.load(open("seeds.json"))
N = S["detector_fp_n_packets"]; START = S["detector_fp_packet_seed_start"]
SIZES = [8, 10, 12, 16, 20, 30, 40, 60, 80]
ALPHA = 0.001


def _chunk(args):
    s, n = args
    return build_pool(s, n)


def build_parallel():
    chunks = [(START + i, 500) for i in range(0, N, 500)]
    with Pool(2) as p:
        parts = p.map(_chunk, chunks)
    return {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}


def cp_upper(x, n, conf=0.95):
    """One-sided Clopper-Pearson upper bound."""
    return 1.0 if x == n else float(stats.beta.ppf(conf, x + 1, n - x))



def main():
    global mu, h, q, pc, K, qstar, rng, Kconst, pool, pmode, probs
    t0 = time.time()
    pool = build_parallel()
    mu, h, q = pool["mu"], pool["h"], pool["q"]
    print(f"built {N} packets in {time.time()-t0:.0f}s", flush=True)
    pc, pmode, probs = ceiling_array(mu)
    K = thresholds_by_prefix(pc, SIZES, ALPHA)               # per-packet exact thresholds
    qstar = float(pc.max())
    rng = np.random.default_rng(S["detector_fp_rater_rng_seed"])

    def binom_tail_k(n, k, qq):
        return float(stats.binom.sf(k - 1, n, qq))
    Kconst = {n: next((k for k in range(1, n + 1) if binom_tail_k(n, k, qstar) <= ALPHA), n + 1) for n in SIZES}

    # ---- null raters (all produce integer 1..5 per item; none uses helper noise) ----
    def r_uniform():            return rng.integers(1, 6, size=h.shape)
    def r_quality():            # tracks true quality
        hi = rng.choice([5, 4], size=h.shape, p=[.6, .4]); me = rng.choice([3, 4], size=h.shape, p=[.6, .4]); lo = rng.choice([1, 2], size=h.shape, p=[.6, .4])
        return np.where(q == 0, hi, np.where(q == 1, me, lo))
    def r_central():            # central tendency: mostly 3, sometimes 2/4
        return rng.choice([2, 3, 4], size=h.shape, p=[.15, .7, .15])
    def r_run_bias():           # per-run random categorical preference shared across all items (strongly correlated)
        w = rng.dirichlet(np.full(5, 0.5), size=h.shape[0])
        cum = w.cumsum(axis=1)[:, None, :]; u = rng.random(h.shape + (1,))
        return (u > cum).sum(axis=2).clip(0, 4) + 1
    def r_global_mode():        # always the single most common helper score
        m = np.bincount(h.ravel(), minlength=6).argmax(); return np.full(h.shape, m)
    def r_feature():            # reimplements the feature baseline exactly but has no access to the noise
        return np.clip(np.rint(mu), 1, 5).astype(int)
    def r_feature_shift():      # same, plus a shared per-run leniency shift (correlated across items)
        return np.clip(np.rint(mu + rng.normal(0, 1, size=(h.shape[0], 1))), 1, 5).astype(int)
    def r_quality_leniency():   # quality-tracking with a per-run leniency shift
        base = np.where(q == 0, 4.5, np.where(q == 1, 3.2, 1.8)) + rng.normal(0, 0.5, size=(h.shape[0], 1))
        return np.clip(np.rint(base + rng.normal(0, 0.6, size=h.shape)), 1, 5).astype(int)
    def r_bayes_mode():         # WORST CASE: always the single most likely helper score given text features
        return pmode
    RATERS = [("uniform", r_uniform), ("quality-tracking", r_quality), ("central-tendency", r_central),
              ("run-level bias (correlated)", r_run_bias), ("global mode", r_global_mode),
              ("feature-reimplementer, no noise", r_feature), ("feature + run shift (correlated)", r_feature_shift),
              ("quality + run leniency (correlated)", r_quality_leniency), ("Bayes-mode (worst case)", r_bayes_mode)]

    out = {"alpha": ALPHA, "n_packets": N, "q_star": qstar, "const_thresholds": Kconst, "sizes": SIZES, "fp": {}, "power": {}}
    L = []; P = L.append
    P(f"Packets per condition: {N}. alpha target 0.001. Per-item ceiling: mean {pc.mean():.3f}, max q* = {qstar:.3f}.")
    P(f"Zero false positives in N packets implies a one-sided 95 percent upper bound of about 3/N = {3/N:.5f}.\n")
    P("Mean exact threshold k_packet(n) (share of packets where it is unreachable in brackets) and constant-q* threshold:")
    for j, n in enumerate(SIZES):
        P(f"  n={n:2d}: per-packet mean k = {K[:, j].mean():5.1f}  ({(K[:, j] > n).mean()*100:4.1f}% unreachable)   constant-q* k = {Kconst[n] if Kconst[n]<=n else 'unreachable'}")
    P("\nFALSE-POSITIVE RATE of per-packet exact rule (count / rate [one-sided 95% CP upper]); rows: rater, columns: n")
    P("  " + " " * 38 + "".join(f"{n:>16d}" for n in SIZES))
    for name, f in RATERS:
        r = f(); eq = (r == h); cs = eq.cumsum(axis=1); row = []; out["fp"][name] = {}
        for j, n in enumerate(SIZES):
            flag = cs[:, n - 1] >= K[:, j]
            x = int(flag.sum()); row.append(f"{x:4d}/{x/N:.5f}[{cp_upper(x,N):.4f}]".rjust(16))
            out["fp"][name][n] = dict(count=x, rate=x / N, cp_upper=cp_upper(x, N))
        P(f"  {name:<38}" + "".join(row))
    # exact (no Monte Carlo error) FP of the Bayes-mode rater: mean tail probability at the per-packet threshold
    P("\nExact expected FP of the Bayes-mode worst-case rater (analytic, no MC error):")
    for j, n in enumerate(SIZES):
        sub = slice(0, 2000)
        from sim_common import poisson_binomial_threshold
        tails = []
        for pk in pc[sub]:
            pp = pk[:n]; k = poisson_binomial_threshold(pp, ALPHA)
            if k > n: tails.append(0.0); continue
            dist = np.array([1.0])
            for pi in pp: dist = np.convolve(dist, [1 - pi, pi])
            tails.append(dist[k:].sum())
        out["fp"].setdefault("exact_bayes_mode", {})[n] = float(np.mean(tails))
        P(f"  n={n:2d}: {np.mean(tails):.5f}   (max over packets {np.max(tails):.5f})")
    # constant-q* rule FP for worst raters
    P("\nFALSE-POSITIVE of the constant-q* rule for correlated/worst-case raters:")
    for name, f in RATERS[-4:]:
        r = f(); eq = (r == h); cs = eq.cumsum(axis=1); row = []
        for n in SIZES:
            if Kconst[n] > n: row.append("   unreach"); continue
            x = int((cs[:, n - 1] >= Kconst[n]).sum()); row.append(f"{x/N:10.5f}")
        P(f"  {name:<38}" + "".join(row))
    # ---- detection power: helper copy with a fraction f of scores replaced by a uniform random score ----
    P("\nDETECTION POWER (share of copied runs flagged; per-packet exact rule). Alteration = fraction of scores replaced by random 1-5:")
    P("  alter  " + "".join(f"{n:>8d}" for n in SIZES))
    for fa in (0.0, 0.1, 0.2, 0.3, 0.5):
        mask = rng.random(h.shape) < fa
        sub = np.where(mask, rng.integers(1, 6, size=h.shape), h)
        cs = (sub == h).cumsum(axis=1)
        row = [(cs[:, n - 1] >= K[:, j]).mean() for j, n in enumerate(SIZES)]
        out["power"][str(fa)] = dict(zip(map(str, SIZES), map(float, row)))
        P(f"  {fa:4.0%}   " + "".join(f"{x:8.3f}" for x in row))
    open("outputs/02_detector_false_positive.txt", "w").write("\n".join(L) + "\n")
    json.dump(out, open("outputs/02_detector_false_positive.json", "w"), indent=1)
    print("\n".join(L)); print(f"total {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
