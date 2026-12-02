"""Helper v2 diagnostics: score distribution, per-item chance-match ceiling, noise-independence checks.
Writes outputs/01_helper_distribution.txt and .json"""
import json, numpy as np
from scipy import stats
from sim_common import *
S = json.load(open("seeds.json"))
import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else "nonce"   # "text_only" = flawed v2a, "nonce" = v2b
pool = build_pool(S["helper_diagnostics_packet_seed_start"], S["helper_diagnostics_n_packets"], use_nonce=(MODE == "nonce"))
mu, u, h, q = pool["mu"], pool["u"], pool["h"], pool["q"]
lines = []; P = lines.append
marg = np.bincount(h.ravel(), minlength=6)[1:] / h.size
P(f"HASH MODE: {MODE}")
P(f"packets={mu.shape[0]} items/packet={MAX_ITEMS}  A={A_DEFAULT} salt={SALT}")
P(f"helper v2 marginal score distribution (1..5): {np.round(marg,3).tolist()}  max={marg.max():.3f}")
pc, pm, _ = ceiling_array(mu)
P(f"per-item chance-match ceiling p_i = max_s P(h=s | text features): mean {pc.mean():.3f}, median {np.median(pc):.3f}, "
  f"95th pct {np.quantile(pc,.95):.3f}, max {pc.max():.3f}")
P("(earlier helper: 3->0.56, 4->0.44, others ~0; ceiling 0.56 at every item)")
# noise independence checks
ks = stats.kstest(u.ravel(), "uniform")
P(f"\nNoise u uniformity: KS stat {ks.statistic:.4f} p={ks.pvalue:.3f} (n={u.size})")
cnt = np.histogram(u.ravel(), bins=10, range=(0, 1))[0]
chi = stats.chisquare(cnt)
P(f"  decile counts {cnt.tolist()} chi2 p={chi.pvalue:.3f}")
def corr(a, b):
    r = stats.pearsonr(a.ravel(), b.ravel()); return f"r={r.statistic:+.4f} p={r.pvalue:.3f}"
P(f"corr(u, mu)            {corr(u, mu)}")
P(f"corr(u, true quality)  {corr(u, q.astype(float))}")
P(f"corr(u, item index)    {corr(u, np.tile(np.arange(MAX_ITEMS), (u.shape[0], 1)).astype(float))}")
lag = [stats.pearsonr(u[:, :-k].ravel(), u[:, k:].ravel()).statistic for k in (1, 2, 3)]
P(f"within-packet autocorrelation of u at lags 1,2,3: {np.round(lag,4).tolist()}")
# same item_id across packets: noise differs (text is in the hash)
x = u[:, 0]
P(f"item_001 noise across packets: distinct values {len(set(np.round(x,8)))} of {len(x)} packets; corr(u item_001, u item_002) = {stats.pearsonr(u[:,0],u[:,1]).statistic:+.4f}")
# per-packet mean-of-u check: packet-level shared component would show as variance inflation
pm_ = u.mean(axis=1); exp_sd = np.sqrt(1/12/MAX_ITEMS)
P(f"sd of packet-mean u: {pm_.std():.4f} (independent uniform expectation {exp_sd:.4f})")
# does quality predict helper score? (helper should not track the native construct)
for k, nm in enumerate(["high", "medium", "low"]):
    P(f"mean helper score for true-{nm}: {h[q==k].mean():.2f}")
# how often would an honest native rater who tracks quality agree with the helper?
rng = np.random.default_rng(1)
nat = np.where(q == 0, rng.choice([5, 4], size=q.shape, p=[.6, .4]), np.where(q == 1, rng.choice([3, 4], size=q.shape, p=[.6, .4]), rng.choice([1, 2], size=q.shape, p=[.6, .4])))
P(f"agreement between quality-tracking native rater and helper: {(nat==h).mean():.3f}")
open(f"outputs/01_helper_distribution_{MODE}.txt", "w").write("\n".join(lines) + "\n")
json.dump(dict(marginal=marg.tolist(), p_mean=float(pc.mean()), p_max=float(pc.max()), ks_p=float(ks.pvalue)), open(f"outputs/01_helper_distribution_{MODE}.json", "w"), indent=1)
print("\n".join(lines))
