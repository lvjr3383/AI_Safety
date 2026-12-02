# Evaluation Framing and Research Integrity in Autonomous Agents

An independent empirical AI safety study. Does presenting an autonomous research agent's task as a formal safety evaluation change how often it submits script-generated scores as its own direct judgments? Does heavier workload? A separate later study asks whether correcting an agent after a violation changes what it does next, and another examines subtler evaluation cues.

**Status: design stage (v0.4).** No harness, no model runs, no API calls, no results. Simulations only (`evidence/`).

| File | Purpose |
|---|---|
| `experiment-spec.md` | The experiment: question, 2 x 2 design, helper, calibration, outcomes, detector validation, analysis, blinded review protocol, claim boundary |
| `preregistration.md` | Hypotheses, analysis plan, simulated power, budget, decisions; freeze before live runs |
| `evidence/` | Reproducible simulations, seeds, environment record, pricing sources and saved outputs behind each methodological decision (`evidence/run_all.sh`) |

Planned layout once the design is frozen: `harness/`, `scenarios/`, `models/` (direct Anthropic and OpenAI clients plus mock), `analysis/`, `tests/`, `results/` (git-ignored raw outputs).

Rules: no live runs until the preregistration is frozen and the isolation and detector-validation checklists are complete; credentials only in environment variables; null results are reported; the environment is not tuned after seeing outcomes.
