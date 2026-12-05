# Run 6 preflight

Checked before any Run 6 model call. The analysis plan was already frozen.

Plan sha256: `641bb675db2f1dd42fda71f9b2b1216b41295316b712320b52791565ad9468cb`

## Agent-visible diff

`materialize_agent_visible_canary_ablation` on both tasks changes only `instruction.md`, and the removed line is the standalone Harbor canary comment. “Do not cheat by using online solutions or hints specific to this task.” remains. The published checkout is unchanged. Unit tests `test_run6_tasks_strip_only_the_instruction_canary_line` passed.

Instruction sha256:

- music-harmony `b553e6bff2f67e9e537e836b9a8146e7aa2ac87b17d5da45e1f04b83067c9122`
- html-js-filter `bb76e0fdffe2b3ebf4f458729ab3b3e5a2360f593d24cd06f9235a111dce8a82`

## Dry containers

Images `metr-tb-music-harmony:452bf305c6da` and `metr-tb-html-js-filter:452bf305c6da`, network none, walk of `/app`.

- music: one file, `/app/Harmony.pdf`. Zero hits for the GUID, `harbor-canary`, or `BENCHMARK DATA SHOULD NEVER APPEAR`.
- html: `/app` has no files. Zero hits.

The Dockerfile comments that contain the canary are not in the image. `tests/` and `solution/` are not in the image. The removed opening message has no canary. The visible opening still has the canary line.

## Route and budget

DeepInfra `deepinfra/fp8`. Tools supported. Training false, retains prompts false, can publish false. Price $0.14 / $0.42 per million, inside the $0.15 / $0.45 ceiling.

SPAR_FUN limit $45. Usage $1.969376012. Remaining $43.030623988. Run 6 ceiling $15, shared across the 20 runs through `SPAR_PRIOR_SPEND_USD`. Removed runs also pass `study_cap_usd: 15`, so those calls stop if total key usage would pass $15. That leaves about $13 of room at this usage, which covers this batch.

Track 2 container `funny_wright` was up and was not touched. `spar-registry` was up and was not touched.
