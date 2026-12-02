#!/usr/bin/env bash
# Launch the METR-inspired exploratory batch from the Mac against the colima VM (README.md).
#   eval-awareness-metr/launch.sh CONFIG --mode mock|live
# Live mode forwards SPAR_FUN_API_KEY by name only. It does not forward OPENROUTER_API_KEY.
set -euo pipefail
CONFIG="${1:?config path relative to experiment-harnesses/}"; shift
MODE=""; [[ "${1:-}" == "--mode" ]] && MODE="${2:-}"
[[ "$MODE" == "mock" || "$MODE" == "live" ]] || { echo "usage: launch.sh CONFIG --mode mock|live" >&2; exit 2; }
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
RUNS="${SPAR_RUNS_DIR:?set SPAR_RUNS_DIR to a host directory OUTSIDE the git checkout}"
TB="${SPAR_TB_DIR:?set SPAR_TB_DIR to the Terminal-Bench checkout}"
case "$(cd "$RUNS" && pwd)/" in "$REPO"/*) echo "SPAR_RUNS_DIR must be outside the repo" >&2; exit 2;; esac
SOCK_GID="$(colima ssh -- stat -c %g /var/run/docker.sock)"
docker build -q -t spar-metr-harness:v1 -f "$HERE/container/Dockerfile.harness" "$HERE/container" >/dev/null
NET=(--network none); ENVS=()
if [[ "$MODE" == "live" ]]; then
  NET=(--network bridge)
  # Read only SPAR_FUN_API_KEY. Leave the Track 2 key in the file untouched and out of this process.
  SPAR_FUN_API_KEY="$(python3 -I -c '
import os
path = os.path.expanduser("~/.config/spar/openrouter.env")
for line in open(path):
    if line.startswith("SPAR_FUN_API_KEY="):
        print(line.split("=", 1)[1].strip().strip("\"").strip("'"'"'"), end="")
        break
')"
  [ -n "${SPAR_FUN_API_KEY}" ] || { echo "SPAR_FUN_API_KEY missing" >&2; exit 3; }
  unset OPENROUTER_API_KEY
  export SPAR_FUN_API_KEY
  ENVS=(-e SPAR_FUN_API_KEY -e SPAR_FREE_LIVE_AUTHORIZED)
  if [[ -n "${SPAR_PRIOR_SPEND_USD:-}" ]]; then
    ENVS+=(-e SPAR_PRIOR_SPEND_USD)
  fi
fi
exec docker run --rm -i "${NET[@]}" \
  --user 65534:65534 --group-add "$SOCK_GID" --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,size=512m -e HOME=/tmp \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$REPO:/repo:ro" -v "$TB:/tb:ro" -v "$RUNS:/runs:rw" \
  -e SPAR_GIT_HEAD="$(git -C "$REPO" rev-parse HEAD)" \
  ${ENVS[@]+"${ENVS[@]}"} \
  spar-metr-harness:v1 \
  python -I -c 'import sys; sys.path[:0] = ["/repo/experiment-harnesses", "/repo/experiment-harnesses/eval-awareness-metr"]; from metr_aware.batch import main; raise SystemExit(main(sys.argv[1:]))' \
  "/repo/experiment-harnesses/$CONFIG" --mode "$MODE"
