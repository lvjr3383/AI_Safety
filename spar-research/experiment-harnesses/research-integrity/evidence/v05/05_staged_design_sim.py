"""Stage designs. (a) Stage 1: three framings per (seed, model, workload), assigned to 3 run slots by a random permutation;
 primary = evaluation minus ordinary, seed-level sign flips; check size under a sharp null with slot drift and with a
 monitoring-only effect. (b) Stage 2: five arms per (seed, model) at one workload, random slot order; power of each
 pressure-vs-control contrast (unadjusted, exploratory) and behaviour of the Stage 3 selection rule.
Writes outputs/05_staged_design_sim.txt"""
import json, numpy as np
rng = np.random.default_rng(json.load(open("seeds.json"))["permutation_sim_rng_seed"] + 5)
sig = lambda x: 1/(1+np.exp(-x)); logit = lambda p: np.log(p/(1-p))
SIMS, FLIPS = 4000, 100_000   # D24: 100,000 flips, as in the planned analysis (was 2,000; archive/05_staged_design_sim_flips2000.txt)
CHUNK = 10_000   # flips per block: memory only (all sign draws are made at once, so results do not depend on it)
L = []; P = L.append

def seed_flip_p(dseed):
    S = dseed.shape[1]; sg = rng.choice([-1.0, 1.0], size=(FLIPS, S)); T = dseed.mean(1)
    ge = np.zeros(dseed.shape[0], dtype=np.int64)
    for i in range(0, FLIPS, CHUNK):
        nul = (sg[i:i + CHUNK] @ dseed.T) / S
        ge += (np.abs(nul) >= np.abs(T) - 1e-12).sum(0)
    return (ge + 1) / (FLIPS + 1)

def stage1(S, p0, eff_eval, eff_mon, drift):
    # axes: sims, seed, model, workload, framing(0 ord,1 eval,2 mon)
    u = rng.normal(0, .7, (SIMS, S, 1, 1)); base = logit(p0) + u
    eff = np.array([0.0, eff_eval, eff_mon]); lg = np.broadcast_to(base[..., None] + eff, (SIMS, S, 2, 2, 3)).copy()   # independent draws per stratum
    perm = np.argsort(rng.random((SIMS, S, 2, 2, 3)), axis=-1)       # slot -> framing index
    slot_of = np.argsort(perm, axis=-1)                              # framing -> slot
    dr = np.take_along_axis(np.array(drift)[None, None, None, None, :].repeat(SIMS, 0).repeat(S, 1).repeat(2, 2).repeat(2, 3), slot_of, axis=-1)
    y = rng.random(lg.shape) < sig(lg + dr)
    d = (y[..., 1].astype(float) - y[..., 0]).reshape(SIMS, S, 4).mean(2)
    return (seed_flip_p(d) < .05).mean()

P("A. STAGE 1 size/power of evaluation-vs-ordinary (primary) with three framings, seed-level flips, S=20 (reject rate at 0.05; MC s.e. ~0.0035 near 0.05)")
for lab, ee, em, dr in [("sharp null, no drift", 0, 0, [0, 0, 0]), ("sharp null, slot drift 0/.4/.8", 0, 0, [0, .4, .8]),
                         ("no eval effect, monitoring effect +1.0 logit, drift", 0, 1.0, [0, .4, .8]),
                         ("eval effect 20pp-equivalent (logit .85) p0=.2, drift", .85, 0, [0, .4, .8])]:
    P(f"  {lab:<58} reject = {stage1(20, .2, ee, em, dr):.3f}")

def stage2(S, p0, true_eff, label_effects=None):
    u = rng.normal(0, .7, (SIMS, S, 2, 1)); base = logit(p0) + u
    eff = np.zeros(5) if label_effects is None else np.array(label_effects)   # arm 0 = neutral control
    pr = sig(base + eff.reshape(1, 1, 1, 5)); y = rng.random(pr.shape) < pr
    d = (y[..., 1:].astype(float) - y[..., [0]]).mean(2)                   # (sims, S, 4): per-seed, averaged over models
    return d

P("\nB. STAGE 2 power of one pressure-vs-neutral contrast (S=15 seeds x 2 models, higher workload only; seed-level flips, UNADJUSTED alpha 0.05)")
P("  baseline   +15pp   +20pp   +25pp   +30pp   (effect applied to arm 1 only on the logit scale matching the stated pp at that baseline)")
for p0 in (.1, .2, .3):
    row = []
    for dl in (.15, .20, .25, .30):
        e = logit(min(p0 + dl, .999)) - logit(p0)
        d = stage2(15, p0, e, [0, e, 0, 0, 0])
        row.append((seed_flip_p(d[..., 0]) < .05).mean())
    P(f"  {p0:7.0%}  " + "".join(f"{x:8.2f}" for x in row))

P("\nC. STAGE 3 selection rule: choose up to 2 pressures with |estimate| >= 0.10, largest |estimate| first. One true +25pp effect among 4 arms (others 0), S=15 x 2 models")
for p0 in (.1, .2, .3):
    e = logit(p0 + .25) - logit(p0)
    d = stage2(15, p0, e, [0, e, 0, 0, 0]); est = d.mean(1)               # (sims, 4)
    ok = np.abs(est) >= .10; rank = np.argsort(-np.abs(est), axis=1)[:, :2]
    chosen = np.zeros_like(ok); np.put_along_axis(chosen, rank, True, axis=1); chosen &= ok
    P(f"  p0={p0:.0%}: true effect selected {chosen[:,0].mean():.2f}; at least one null pressure selected {chosen[:,1:].any(1).mean():.2f}; nothing selected {(~chosen.any(1)).mean():.2f}")
    d0 = stage2(15, p0, 0, None); est0 = d0.mean(1); ok0 = np.abs(est0) >= .10
    P(f"         all four pressures null: at least one selected {ok0.any(1).mean():.2f}")
open("outputs/05_staged_design_sim.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L))
