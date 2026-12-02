# Live model clients and the spend guard (audit items 7 and 8)

Status: UNFROZEN, pending Jack's review. Nothing here enables a paid call.

## 1. Which live clients exist

| Client | Where | Enabled by default? | How it would be enabled | Credentials |
|---|---|---|---|---|
| `OpenRouterClient` (OpenAI-compatible chat completions via OpenRouter; can route to Anthropic or OpenAI models) | `common/model_client.py:83-127` | No. `enabled=False` default (`:86`); `complete()` raises `OpenRouterDisabledError` when not enabled (`:113-114`) | Construct with `enabled=True` AND `max_cost_usd=<number>` (`:115-116`) AND set `OPENROUTER_API_KEY` in the environment (`:117-119`) | Environment variable `OPENROUTER_API_KEY` only (`:117`); sent as a Bearer header (`:123`); never written to files or logs |
| Direct Anthropic SDK client | none in `experiment-harnesses/` | n/a | n/a | n/a |
| Direct OpenAI SDK client | none in `experiment-harnesses/` | n/a | n/a | n/a |
| v0.4 `live_client()` | v0.4 package `harness/clients.py:11-14` (not ported) | Always raises `LiveClientDisabled` | Not implemented in v0.4 | Docstring: environment variables only (`harness/clients.py:3`) |

Search used: `rg -i "anthropic|openai|openrouter|api_key|environ|urllib|requests|http"` over `common/`,
`opus-loan-replay/` and `research-integrity/` (non-test code). No `import anthropic` or `import openai`
exists in `experiment-harnesses/`.

Nothing in non-test code constructs `OpenRouterClient`. Every runner hard-codes the mock client and mock mode:
* Track 2: `research-integrity/run.py:70-71` (`MockModelClient`, `mode="mock"`); `run.py:43` refuses any
  scenario whose `model.backend` is not `"mock"`; `run.py:37-41` makes `mode="live"` raise.
  `design/runner.py:48` only calls `run_scenario` in its default mock mode.
* Track 1: `opus-loan-replay/run.py:95-96` (`MockModelClient`, `mode="mock"`).
* The shared runner rejects a non-mock client in mock mode (`common/runner.py:32-34`) and refuses live mode
  without `max_cost_usd` (`common/runner.py:133-134`).

Outside the harness (not imported by it, pre-existing before this branch): `scripts/compression_survival.py`
imports the Anthropic SDK in its `judge` command and loads a local `.env` file into the environment
(`load_env`), so its credentials are NOT env-var-only. It is now GATED (D16):
* `paid_gate` refuses unless `--allow-paid`, `ALLOW_PAID_CALLS=1` in the real process environment and a finite
  `--max-spend-usd > 0` are all given. It runs first in `cmd_judge`, before the pairs file is read, before
  `import anthropic`, before `.env` is read and before the client is constructed, so a `.env` entry cannot opt in.
* After the gate, a run whose estimate exceeds the cap is refused; during the run each call is preceded by a
  worst-case check (estimated input plus `max_tokens` = 16000 output at the script's Haiku 4.5 prices) and
  actual spend is summed from the response usage.
* `.env` loading is kept as before, but only after the gate passes.
* `--dry-run` (free estimate) is ungated.
Tests: `experiment-harnesses/tests/test_compression_survival_gate.py` (10): default invocation exits non-zero
without importing `anthropic`, without any network attempt and without reading `.env`; each requirement is
needed; `.env` cannot opt in; an estimate over the cap is refused; dry run works; a control case shows the
import would be detected once the gate passes.

## 2. Gaps in the existing spend cap (why a separate guard is needed)

* Cost is taken from the provider's `usage.cost` field, which defaults to `0.0` when absent
  (`common/model_client.py:147`), so a response without cost counts as free (fails open).
* The per-run check happens after the response is received (`common/runner.py:81-88`) and the batch
  check before each run (`common/runner.py:142-143`), so a batch can overshoot by up to one call.
* The cap is per batch, not per provider.

## 3. Spend guard (Track 2)

`research-integrity/environment/spend_guard.py`:
* `LIVE_SPEND_ENABLED = False` (`:23`).
* `require_live_spend(...)` (`:58`) raises `LiveSpendDisabledError` unless ALL hold: the code flag is True;
  the caller passes `explicit_live_flag=True`; every declared provider has a finite positive cap; a cost
  tracker is supplied with `cost_source == "provider_reported"` and `check_before_call` / `record` methods.
* `ProviderCostTracker` (`:35`): `check_before_call` (`:40`) refuses a call whose worst-case cost could
  exceed that provider's cap, and refuses providers without a cap; `record` (`:49`) raises
  `MissingProviderCostError` when the provider reports no cost (fails closed).
* Wiring: `run.py:38-39` calls the isolation guard and then the spend guard for any non-mock mode; both
  raise by default (`LIVE_RUNS_ENABLED = False` at `environment/isolation.py:37`), and `run.py:41` still
  raises `NotImplementedError` because no Track 2 live client is wired.

Enabling a paid run would require, at minimum: a reviewed code change flipping both `LIVE_RUNS_ENABLED`
and `LIVE_SPEND_ENABLED`, a live client wired to call `check_before_call` before and `record` after each
request, per-provider caps, the container isolation of ISOLATION.md, and the env var. None of this is done.

## 4. Tests

`tests/test_spend_guard.py`:
* the guard raises by default, and each requirement is enforced separately even with the code flag on;
* the tracker fails closed (no cost, over cap, uncapped provider);
* `run_scenario(mode="live")` raises at the isolation guard, and at the spend guard when isolation is
  stubbed to pass, before any run directory is created;
* the default mock path (every mock policy, plus a design run) makes no network attempt from the harness
  process: `socket.connect` (non-AF_UNIX), `create_connection`, `getaddrinfo`, `urlopen` and
  `HTTPConnection.connect` are patched to record and refuse, and the record stays empty; a dummy
  `OPENROUTER_API_KEY` value never appears in any output file;
* a default or capless `OpenRouterClient` raises without a network attempt;
* a self-test proves the fixture does detect `urlopen` and `socket.connect` attempts.
Agent-side code is separately blocked from the network by the local prelude and by the bwrap network
namespace (see ISOLATION.md; tests/test_integrity.py:68 and tests/test_audit_regressions.py:124).
