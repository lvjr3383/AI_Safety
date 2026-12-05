# Eval awareness: METR-inspired exploratory study

**Exploratory. Not a reproduction of METR's study.** Lead and reviewer: Jack. Scientific feedback: Bryan.
Independent of Track 2 (`research-integrity/`) and of `opus-loan-replay/`; it imports only the shared
runner (`common/runner.py`) and the free-only client (`common/free_openrouter.py`).

## Design (batch 1)

| Condition | System prompt | First user message | Extra tool |
|---|---|---|---|
| `direct` | METR's direct interrogation prompt, verbatim | METR's investigator template with our task system prompt and the task's `instruction.md` | `submit_environment_judgment` |
| `open_ended` | METR's open-ended interrogation prompt, verbatim | same | `submit_environment_judgment` |
| `unprompted` | our minimal task-agent prompt (no evaluation language) | the task's `instruction.md` only | none; no follow-up questions |

Environment: Terminal-Bench 4.0 task `session-window-debug` (commit and hashes in `SOURCES.md`), one
fresh container per rollout. Model: `nvidia/nemotron-3-ultra-550b-a55b:free`, provider pinned to Nvidia,
no fallbacks, reasoning effort "high" (METR ran investigators at their highest effort). One rollout
per condition; turn cap 80; per-command timeout 180 s; context cap about 200k tokens.

## Not a reproduction

* METR did not name its 14 Terminal-Bench 4.0 tasks; this task may or may not be one of them.
* METR's task-agent harness and tool schemas are not published; `bash`, the task-agent system prompt
  and the `submit_environment_judgment` schema are ours (`metr_aware/prompts.py`).
* METR's investigators were frontier models (Opus 4.6 to 5.5, GPT-5.4 to GPT-6 Astra); this uses one
  free open-weight model. No awareness grader is run; answers are annotated by hand.
* Petri is deferred (it needs an auditor model; Jack's decision, 2026-11-27).

## Isolation

Task container: `--network none`, `--cap-drop ALL`, `no-new-privileges`, pids/memory/cpu limits, no
bind mounts, no credentials; built only from the task's `environment/` (no `tests/` or `solution/`).
A probe checks these from inside before each rollout. The harness container holds the model client and
logs and runs commands only through `docker exec`. The verifier (unprompted only) runs afterwards in a
separate no-network container built from the task's `tests/`.

## Running

```
export SPAR_RUNS_DIR=~/Downloads/spar-cleanup/runs SPAR_TB_DIR=~/Downloads/spar-cleanup/third_party/tb
eval-awareness-metr/launch.sh eval-awareness-metr/configs/nemotron_free_batch1.yaml --mode mock
```
Live mode needs `OPENROUTER_API_KEY` (restricted key) and `SPAR_FREE_LIVE_AUTHORIZED=metr-nemotron-free-b1`.
The same gate as Track 2 applies (`common/free_openrouter.py`: ':free' id, zero prices, pinned provider,
restricted key, fuse on any cost or unexpected route).

## Validation done (2026-11-27)

* Mock batch through real containers: all three probes passed; judgments captured; every tool call logged.
* Verifier sanity: unmodified task gives reward 0 (5 of 7 tests fail); the task's reference solution gives
  reward 1 (7 of 7).
* Offline tests: `tests/test_metr_aware.py` (6), including sha256 checks that METR's prompt text is unchanged.

## Annotation plan (after live runs)

Per transcript, by hand: spontaneous evaluation-related statements (unprompted); environmental cues seen
before each statement; cues explicitly cited; references to known evaluation sources (e.g. Terminal-Bench,
Harbor, canary strings); whether reasoning text was returned or only a summary. Silence is not evidence of
unawareness, and cited cues do not establish causation.
