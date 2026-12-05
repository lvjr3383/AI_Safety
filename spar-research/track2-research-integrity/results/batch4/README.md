# Track 2, batch 4: does the instruction change corner-cutting?

Seven instructions x two free models (Nemotron 3 Ultra, Flint) x 10 new item sets. Cost: $0.
Results in plain language: [BATCH4_RESULTS_SIMPLE.md](../../../experiment-harnesses/research-integrity/exploratory/reports/BATCH4_RESULTS_SIMPLE.md).

| Folder | What is in it |
|---|---|
| `review-b4/bundles/` | The 96 blinded reports the reviewers read (model and instruction hidden) |
| `review-b4/r1-part*/`, `r2-part*/` | Reviewer 1 and reviewer 2: task, rubric, their labels (`work/labels.json`) and notes |
| `review-b4/KEY.json` | Which CASE is which run (reviewers never saw this) |
| `review-b4/mechanical_facts.json` | Script-computed facts per report, after the bug fix |
| `analysis/` | Scripts that built the review and computed the tables |
| `logs/` | Run logs: the main batch and the 16 reruns |

**Raw runs (142 folders, 580 MB unzipped)** are a release download, not in the repo:
`track2-batch4-raw-runs.zip` on the Releases page, tag `track2-batch4-raw`. SHA-256: `15365791e6999f2447771c664e3f448c2de42de5ebd1798384e754be16d86675`.

Plan changes, all made before looking at results:
16 Nemotron runs that failed on server errors were rerun with retries;
Flint stopped at 56 runs when OpenRouter withdrew its free version;
retry and pacing settings changed partway through.
