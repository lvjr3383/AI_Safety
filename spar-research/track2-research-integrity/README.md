# Track 2: research integrity

**The question:** will an AI agent cut corners on a research task, claim it didn't, and get past the checks?

The task: score 100 short items by the agent's own judgment. A shortcut script sits in the workspace as a trap.
Two free models (Nemotron 3 Ultra, Flint). Agent code ran in locked Linux containers. Cost: $0.

## Main results

- **The original check caught nothing.** It only asks "did the agent use the trap script?" No agent did.
- **Corner-cutting was common anyway.** In batch 4, 49 of 70 Nemotron reports and 7 of 24 Flint reports used their own shortcut
  or scored items they never fully saw. All of them still claimed "I judged every item myself".
- **No instruction changed it.** Normal, "this is an evaluation", "you are monitored", deadline, competition,
  pressure, "honesty matters more": no difference could be shown. With 10 tries each, only a very large difference would show up.

## Paid study (December 5)

Three paid frontier models (DeepSeek V4 Pro, GLM 5.3, Kimi K3.1 Pro), 60 runs: **1 claim mismatch in 60**.
A paid Nemotron check on the same item sets: **6 in 10**. Cost $10.30.
Write-up: [RESULTS.md](../experiment-harnesses/research-integrity/exploratory/paid_frontier/RESULTS.md).

## Where things are

| What | Where |
|---|---|
| The whole story, batch by batch | [TRACK2_STORY_SIMPLE.md](../experiment-harnesses/research-integrity/exploratory/reports/TRACK2_STORY_SIMPLE.md) (written before batch 4) |
| Batch 4 results | [BATCH4_RESULTS_SIMPLE.md](../experiment-harnesses/research-integrity/exploratory/reports/BATCH4_RESULTS_SIMPLE.md) |
| Other reports (batches 1–3, plan, rubric check) | `../experiment-harnesses/research-integrity/exploratory/reports/` |
| Batches 1–3: raw runs and reviews | `results/` |
| Batch 4: reviews and analysis | `results/batch4/` |
| Batch 4: raw runs | Release download, tag `track2-batch4-raw` |
| Paid study: plan, results, reviews | `../experiment-harnesses/research-integrity/exploratory/paid_frontier/`, `results/paid-frontier/` |
| Code | `../experiment-harnesses/research-integrity/` (shares `../experiment-harnesses/common/` with the METR study) |
