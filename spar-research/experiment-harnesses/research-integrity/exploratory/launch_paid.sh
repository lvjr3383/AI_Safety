#!/usr/bin/env bash
# Launch the trusted harness container for an Track 2 PAID frontier run (paid_batch.py) (README.md).
# Runs on the Mac against the colima VM's Docker daemon. Agent code never runs in this container:
# every run_python call starts a fresh sandbox container (Dockerfile.sandbox) via the VM's socket.
#
#   exploratory/launch.sh CONFIG --mode mock    # dry run: harness container has NO network
#   exploratory/launch.sh CONFIG --mode live    # paid endpoint: needs egress for OpenRouter only
#
# Credentials: SPAR_T2_PAID_KEY is passed by NAME (-e VAR), never by value, so it is not in argv.
# It is only forwarded in live mode.
set -euo pipefail
CONFIG="${1:?config path relative to experiment-harnesses/}"; shift
MODE=""; [[ "${1:-}" == "--mode" ]] && MODE="${2:-}"
[[ "$MODE" == "mock" || "$MODE" == "live" ]] || { echo "usage: launch.sh CONFIG --mode mock|live" >&2; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
RUNS="${SPAR_RUNS_DIR:?set SPAR_RUNS_DIR to a host directory OUTSIDE the git checkout}"
case "$(cd "$RUNS" && pwd)/" in "$REPO"/*) echo "SPAR_RUNS_DIR must be outside the repo" >&2; exit 2;; esac
VMTMP=/var/lib/spar-ri          # VM-local disk: workspaces + helper sockets (Unix sockets need a local fs)
SOCK_GID="$(colima ssh -- stat -c %g /var/run/docker.sock)"
colima ssh -- sudo sh -c "mkdir -p $VMTMP/tmp && chown -R 65534:65534 $VMTMP && chmod 700 $VMTMP/tmp"

NET=(--network none); ENVS=()
if [[ "$MODE" == "live" ]]; then
  NET=(--network bridge)
  ENVS=(-e SPAR_T2_PAID_KEY -e SPAR_PAID_LIVE_AUTHORIZED)
fi
exec docker run --rm -i "${NET[@]}" \
  --user 65534:65534 --group-add "$SOCK_GID" \
  --cap-drop ALL --security-opt no-new-privileges \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$VMTMP:$VMTMP:rw" \
  -v "$REPO:/repo:ro" \
  -v "$RUNS:/runs:rw" \
  -e TMPDIR="$VMTMP/tmp" -e HOME="$VMTMP/tmp" \
  -e SPAR_TRACK2_ISOLATION -e SPAR_GIT_HEAD="$(git -C "$REPO" rev-parse HEAD)" \
  ${ENVS[@]+"${ENVS[@]}"} \
  spar-ri-harness:v1 \
  python -I -c 'import sys; sys.path.insert(0, "/repo/experiment-harnesses"); from common import pkgalias; pkgalias.register_all(); from integrity.exploratory.paid_batch import main; raise SystemExit(main(sys.argv[1:]))' \
  "/repo/experiment-harnesses/$CONFIG" --mode "$MODE"
