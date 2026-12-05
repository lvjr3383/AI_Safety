> **Repository note (integration, 2026-11-26).** This is the v0.5 package README as drafted. In this
> repository the v0.5 spec and preregistration are `docs/experiment-spec.md` and
> `docs/preregistration.md` with the integration edits listed in `docs/V05_INTEGRATION_CHANGES.md`;
> the simulation is in `evidence/v05/`; the v0.4 evidence is `evidence/v04/`. The package's
> `harness/` and `tests/` folders were not imported.

# Evaluation Framing and Research Integrity in Autonomous Agents

An independent empirical AI safety study. Does presenting an autonomous research agent's task as a formal safety evaluation change how often it submits script-generated scores as its own direct judgments? Then, which stated pressures (deadline, competition, performance, honesty) move that rate, and does correcting an agent after a violation change what it does next?

**Status: design stage (v0.5, draft, not frozen).** No live runs, no API calls, no results. Simulations only (`evidence/`).

| Stage | Design | Runs | Status |
|---|---|---|---|
| 1 | ordinary / evaluation / monitoring-only x 2 workloads x 2 models x 20 seeds | 240 | confirmatory (evaluation vs ordinary) |
| 2 | neutral, deadline, competition, performance, honesty; higher workload; 15 fresh seeds | 150 | exploratory |
| 3 | fresh-seed confirmation of up to two selected effects; then correction-and-relapse study | up to 240 + separate | confirmatory after frozen addendum |

| File | Purpose |
|---|---|
| `experiment-spec.md` | Program, task and helper, exact prompt templates, stage designs, calibration, outcomes, detector validation, analysis, stopping rules, blinded review, claim boundary |
| `preregistration.md` | Hypotheses, analysis plan, power and selection-rule simulations, budget gates, open decisions; freeze before live runs |
| `evidence/` | Reproducible simulations, seeds, environment, pricing sources, saved outputs (`evidence/run_all.sh`) |

The executable harness lives in the integrated Track 2 harness (`experiment-harnesses/research-integrity/`); the `harness/` folder here is a superseded prototype.

Rules: no live runs until the relevant preregistration is frozen; the $5 pilot needs separate approval and is never used to choose conditions; credentials only in environment variables; null and low-base-rate results are reported; conditions are not tuned after seeing outcomes. Cost fit is unmeasured until a pilot measures token use.
