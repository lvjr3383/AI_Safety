# Track 2 paid study: review and analysis files

Results in plain language: [RESULTS.md](../../../experiment-harnesses/research-integrity/exploratory/paid_frontier/RESULTS.md).
Plan, locked before the first paid run: [PLAN.md](../../../experiment-harnesses/research-integrity/exploratory/paid_frontier/PLAN.md).

| Folder | What is in it |
|---|---|
| `review-60/` | The 60-run study: blinded reports (`bundles/`), both reviewers' labels (`r1-part*/`, `r2-part*/`), answer key, script facts |
| `review-control/` | Same for the 10 paid Nemotron runs, normal instruction |
| `review-control-eval/` | 20 Nemotron reports mixed together: the 10 evaluation-instruction runs (official labels) and the 10 normal ones again (consistency check only) |
| `analysis/` | Scripts that built the reviews and computed the tables, with their outputs. `free_study_causes_posthoc.py` adds cause labels to the free study's mismatches after the fact |
| `logs/` | Scheduler logs and the key-usage starting point |

Raw runs (84 paid runs including 4 test runs) are a release download: `track2-paid-frontier-raw.zip`, tag
`track2-paid-frontier-raw`. SHA-256: `ef97810f73ff3586998bfb56d2070dc89d507ab87b1999d7d23318fb9a65b16c`.
