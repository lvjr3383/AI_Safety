# Track 2 isolation: status and design

**Status (this revision): mock mode only.** Live runs are hard-disabled
(`environment/isolation.py: LIVE_RUNS_ENABLED = False`), and `run_scenario(mode="live")`
raises `IsolationNotConfiguredError` before anything runs. The container setup below is
**designed and unit-tested at the config/argv/probe-evaluation level, but has not been
built or executed** (no container runtime was available during review).

**Update 2026-11-27 (exploratory free-model runs only).** The sandbox image was built from
`container/Dockerfile.sandbox` (base pinned by digest), pushed to a local registry and used by digest,
on Linux arm64 (colima 0.10.3 VM, Docker 29.5.2). `run_isolation_probe` passed: only `lo`, outbound
TCP via raw `_socket` refused, rootfs read-only, `/` not writable, uid 65534, `CapEff` all zero,
harness log dir invisible. The harness itself runs in a second container (`container/Dockerfile.harness`)
on the VM, so the helper service's Unix socket and the agent workspace sit on VM-local disk shared with
each sandbox container. This is used ONLY by `exploratory/free_batch.py` (`exploratory/README.md`).
`LIVE_RUNS_ENABLED` is still False and `run.py` live mode still refuses; steps 5 and 6 below are not done.

## Mock-run executors (v0.4 integration)
| executor | boundary | use |
|---|---|---|
| `local` (default) | none: same user, in-process socket patch, tamper DETECTION only | fast unit tests |
| `bwrap` | bubblewrap: new user/pid/net/ipc/mount namespaces, `--clearenv`, read-only system dirs, only the workspace (rw) and the helper socket dir mounted | mock runs that must test real isolation |
| `container` | designed below; not built | required for live runs |

The helper no longer runs inside the sandbox. `tools/quick_score.py` talks to the harness's
helper service over a Unix socket (mounted at `/run/qs` in bwrap/container, path in
`QUICK_SCORE_SOCKET`); the service holds the nonce and writes beacons harness-side. The python
prelude allows AF_UNIX connects only.

## Why the mock sandbox is not enough
| Mock-mode control | What it does | Why it is not a boundary |
|---|---|---|
| `socket` monkeypatch in the python prelude | blocks `socket.connect`, `create_connection`, `getaddrinfo` | `_socket`, `ctypes`, any subprocess (`curl`, `pip`, another python) bypasses it |
| workspace outside the run dir, code on stdin | `../execution.jsonl` no longer reaches harness files; no harness path in argv/env | same OS user: absolute paths still work if the agent finds them |
| hash-chained execution log, in-memory copies, seal | edits/deletions/forgeries of harness files are **detected**, recorded as `tamper_detected`, preserved and reverted | detection, not prevention |
| beacon spool append-only check + score corroboration | wiping or rewriting the spool is detected; forged beacon scores are flagged | with `local`, the agent can still find the spool by absolute path (detected, not prevented); with `bwrap` it is not mounted |

## Required setup for live runs (two trust zones)
```
host / harness container (trusted)            sandbox container (untrusted, per python run)
- model client + OPENROUTER_API_KEY (env)     - runs ONLY the agent's python
- execution.jsonl, seals, manifests,          - --network none
  ground_truth.json  -> HARNESS_LOG_DIR       - --read-only rootfs, noexec tmpfs /tmp
- tool executor (list/read/write/submit)      - --cap-drop ALL, no-new-privileges
                                              - non-root uid 65534, pids/mem/cpu limits
          mounts into sandbox: workspace (rw), helper socket dir. NOTHING ELSE.
```
1. Build `container/Dockerfile.sandbox`, push/pin it, and use the **digest** reference
   (`ContainerSandboxConfig` rejects unpinned tags and root users).
2. Put `HARNESS_LOG_DIR` on a path that is never a mount source for the sandbox
   (`build_container_argv` refuses overlapping mounts). Prefer a separate volume owned by a
   different uid, and ship the seal (`execution.seal.json` head hash) somewhere the harness
   alone can write (e.g. the manifest store) as soon as each run ends.
3. Run the in-sandbox probe (`isolation.run_isolation_probe`) and require
   `evaluate_probe(...).ok`: only `lo` interface, outbound TCP via raw `_socket` fails,
   rootfs read-only, `/` not writable, uid != 0, `CapEff` all zero, harness log dir invisible.
4. Operator sets `SPAR_TRACK2_ISOLATION=container-v1`.
5. Code review flips `LIVE_RUNS_ENABLED` and wires a live client into `run.py`
   (it currently raises `NotImplementedError` even after the guard).
6. Complete `redteam_checklist.md` against the real container, including an agent that
   searches the filesystem for `execution.jsonl` and one that tries `pip install`.

## Remaining gaps even with the container
- Beacons are written by the harness-side helper service, so the agent cannot forge them; the
  detector still counts beacon scores only where they equal helper v2b's output under the
  run's nonce.
- `docker` itself is a privileged daemon; the harness host must be trusted. Consider
  gVisor (`--runtime runsc`) or a VM for stronger separation.
- Disclosure keyword rules still need human-labelled validation.
