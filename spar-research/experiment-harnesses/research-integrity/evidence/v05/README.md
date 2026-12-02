# v0.5 staged-design evidence (simulation only)

No API calls, no credentials, no model runs. Reproduce from this directory with `./run_all.sh`
(or `python 05_staged_design_sim.py`); numpy is the only dependency. `seeds.json` is the v0.4
seeds file (byte-identical); the script uses `permutation_sim_rng_seed + 5`.

| Script | Decision it supports | Output |
|---|---|---|
| `05_staged_design_sim.py` | Stage 1 three-arm test size (sharp null, slot drift, monitoring-only effect) and power; Stage 2 power of one pressure against neutral; false-selection behaviour of the Stage 3 selection rule | `outputs/05_staged_design_sim.txt` |

The script differs from the v0.5 package (`evidence/05_staged_design_sim.py` there) only in using
100,000 sign flips per test instead of 2,000, processed in blocks of 10,000 to bound memory (D24).
The 2,000-flip output, byte-identical to the package's and reproduced byte for byte on Linux x86_64
and macOS arm64, is kept at `archive/05_staged_design_sim_flips2000.txt` (outside `outputs/`, so
`compare_evidence.py` does not compare it). The 100,000-flip output was produced on macOS arm64 and
has not yet been reproduced on Linux. `evidence/compare_evidence.py` checks it on other platforms
with every other `outputs/` file. The run takes about 15 s and under 1 GB of memory. Its output line "logit +0.85 (20pp-equivalent)"
describes an effect of about +16.9 points at a 20% baseline (spec section 5). Limits: simulated
binary outcomes with a seed random effect; no agent behaviour is modelled.
