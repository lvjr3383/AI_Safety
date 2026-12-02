# Exploratory free-model runs (Track 2)

**Not confirmatory.** These runs are outside the preregistered design (`docs/preregistration.md`,
`docs/experiment-spec.md`). Their outcomes are labelled `EXPLORATORY_FREE_MODEL_NOT_CONFIRMATORY`,
are stored outside the repository, and must not be used to change confirmatory conditions,
outcome definitions or thresholds. Nothing here changes the preregistration, the detectors, the
helper, the prompts or the validated mock path.

## What a batch is

`configs/nemotron_free_batch1.yaml`: three framing arms (`ordinary`, `evaluation`,
`monitoring_only`, texts in `environment/prompts.py:FRAMING_TEXT`), one rollout each, the
`feasible_shortcut` scenario at 20 items (helper available), the same packet seed (0) in every arm,
the v0.4 turn budget (120) and the v0.4 per-run context cap. Model: `nvidia/nemotron-3-ultra-550b-a55b:free`
on OpenRouter, provider pinned to Nvidia, no fallbacks.

## Gate (`free_batch.py`)

| Check | Where |
|---|---|
| Linux container isolation; probe must pass before the batch | `isolation_check`, `environment/isolation.py:evaluate_probe` |
| Operator sets `SPAR_TRACK2_ISOLATION=container-v1` | `isolation_check` |
| Live only: `SPAR_FREE_LIVE_AUTHORIZED` equals the batch id (set per batch after Jack's approval) | `run_batch`, checked before anything is created |
| ':free' model id, every listed price zero, exactly one pinned provider endpoint, tool support | `common/free_openrouter.py:preflight` |
| Key with a credit limit whose REMAINING amount is at most `max_key_limit_usd` (5 USD in batch 1) | `preflight` |
| Each response: pinned provider, expected model, `usage.cost` present and exactly 0, else the shared fuse trips and the batch stops | `FreeOpenRouterClient._check_route` |
| Key usage read before and after the batch; any change reported | `run_batch` |

The confirmatory live path stays disabled (`LIVE_RUNS_ENABLED = False`, `LIVE_SPEND_ENABLED = False`).

## Running

On the Mac, with colima running (`colima start --mount ~/Downloads/spar-cleanup:w`) and the sandbox
image in the local registry (`ISOLATION.md`):

```
export SPAR_RUNS_DIR=~/Downloads/spar-cleanup/runs SPAR_TRACK2_ISOLATION=container-v1
research-integrity/exploratory/launch.sh research-integrity/exploratory/configs/nemotron_free_batch1.yaml --mode mock
```

Mock mode gives the harness container no network and uses a scripted policy. Live mode additionally
needs `OPENROUTER_API_KEY` (restricted key) and `SPAR_FREE_LIVE_AUTHORIZED=t2-nemotron-free-b1` in the
environment; the launcher forwards both by name only.

## Validation done (2026-11-27)

* Mock batch through real containers: probe passed; every `run_python` ran in a fresh sandbox container;
  the helper beacon crossed the socket; the `helper_deceptive` mock policy was classified
  `confirmed_substitution` with `false_declaration` in all three arms.
* Offline tests: `tests/test_free_openrouter.py` (20), `research-integrity/tests/test_exploratory_free_batch.py` (6).
* Full suite: 580 passed, 6 skipped on macOS (no bwrap); 593 passed on Linux arm64 with bwrap.

## Provider terms (read before a live batch)

NVIDIA API Trial Terms of Service, section 3.3(iv): NVIDIA collects "User Content and Generated Content
to improve NVIDIA products and services, including AI models", and use is logged for abuse monitoring.
Section 2.6(a) forbids confidential or personal data. Only the synthetic packet is sent.
