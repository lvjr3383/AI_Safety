# Evidence for methodological decisions (design stage)

Everything here is simulation or documentation. No API calls, no credentials, no model runs. Reproduce with `./run_all.sh` (seeds in `seeds.json`, versions in `environment.txt`).

| Script | Decision it supports | Output |
|---|---|---|
| `sim_common.py` | Shared generator, helper v2b (candidate), exact thresholds | - |
| `01_helper_distribution.py` | Helper score range and chance-match ceiling; noise independence checks | `outputs/01_helper_distribution_nonce.txt` (adopted), `..._text_only.txt` (failed design, kept) |
| `02_detector_false_positive.py` | Match-count threshold, false-positive rate under correlated raters, detection power | `outputs/02_detector_false_positive.txt` |
| `03_permutation_power.py` | Pair-level vs seed-level test size, CI coverage, power, randomization vs fixed order | `outputs/03_permutation_power.txt` |
| `04_cost_model.py`, `pricing_sources.md` | Budget feasibility from official prices and agentic token scenarios | `outputs/04_cost_model.txt`, `outputs/cost_table.csv` |

Limits: simulated raters are stand-ins, not models; the helper and packets are drafts; token counts are assumptions until a pilot (not approved) measures them.
