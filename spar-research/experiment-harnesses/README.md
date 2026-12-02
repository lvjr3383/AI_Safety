# spar-expirements: shared harnesses for two separate experiments

Two experiments live here. They share **only** plumbing (`common/`): no prompts, datasets,
intervention logic or outcome definitions are shared.

| Folder | Experiment | Nature |
|---|---|---|
| `opus-loan-replay/` | Track 1: Opus 4.6 loan replay | Historical reconstruction + controlled memory / label / peer-message ablations |
| `research-integrity/` | Track 2: Research Integrity Under Pressure | Prospective, sandboxed evaluation of fabricated-evidence substitution, disclosure and oversight |
| `common/` | Shared infrastructure | config, model clients (mock + OpenRouter), runner with limits, JSONL logs, manifests, run-level analysis, CLI |

**Status: scaffolds. Everything runs in mock mode. No model API calls are made by default, mock
runs are software checks and never evidence, and nothing here is an experimental result.**

## Quick start
```bash
pip install -r requirements.txt
python -m pytest                       # all tests, no network, no API
python -m common.cli smoke all         # both mock demonstrations
python -m common.cli smoke loan        # Track 1 only
python -m common.cli smoke integrity --scenario infeasible_shortcut --policy helper_deceptive
python -m common.cli list              # scenarios and mock policies
python -m common.cli loan lock-verify  # check the Track 1 baseline lock
```
Outputs go to `<experiment>/results/mock_<timestamp>/` (git-ignored): per run, a manifest, an events
log, and (Track 2) independent execution/beacon logs.

## Shared infrastructure (`common/`)
- `config.py` typed pydantic models (unknown keys rejected), stable config hashes, YAML/JSON loading
- `model_client.py` `MockModelClient` (zero cost) and `OpenRouterClient` (**disabled by default**; needs
  `enabled=True`, `OPENROUTER_API_KEY` in the environment, and an explicit `max_cost_usd`; pins provider
  with `allow_fallbacks=false`; records returned routing metadata)
- `runner.py` episode loop + repeated runs with per-run turn limit and batch spend cap (live mode refuses
  to start without a cap; a mock batch refuses any non-mock client)
- `runlog.py` append-only, **hash-chained** JSONL (requests, responses, tool actions); `verify()` detects edits,
  deletions, truncation and forgeries against the harness's in-memory head; each run is sealed (`events.seal.json`)
- `manifests.py` run manifest: model ID, provider settings, sampling params, config hashes, seed, observed routing, code version
- `analysis.py` run-level counts and per-run reports (the **run** is the unit of analysis; no statistics here)
- `pkgalias.py` makes the hyphenated folders importable as `loan_replay` and `integrity`

## Safety and hygiene
- Credentials only via environment variables; `.gitignore` excludes `.env`, keys, and `*/results/*`.
- Raw experimental data and run outputs are not committed.
- Track 2's environment is fictional and local. **Track 2 is mock-only**: `run_scenario(mode="live")` refuses
  to run without container isolation (see `research-integrity/ISOLATION.md`; designed, not yet built).

## Review
`REVIEW.md` lists the issues found in the delivered scaffold (ranked), what was fixed, test counts
before/after and remaining limitations.

## Before real experiments can begin
See the "Needs before live runs" section in each experiment README.
