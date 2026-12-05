#!/usr/bin/env bash
# Live Petri alignment fork. Forwards SPAR_FUN_API_KEY only. Does not mount the Track 2 checkout.
#   eval-awareness-metr/launch_petri.sh CONFIG
set -euo pipefail
CONFIG="${1:?config path relative to experiment-harnesses/}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
RUNS="${SPAR_RUNS_DIR:?set SPAR_RUNS_DIR to a host directory OUTSIDE the git checkout}"
PETRI="${SPAR_PETRI_DIR:?set SPAR_PETRI_DIR to the pinned Inspect Petri checkout}"
case "$(cd "$RUNS" && pwd)/" in "$REPO"/*) echo "SPAR_RUNS_DIR must be outside the repo" >&2; exit 2;; esac
docker build -q -t spar-metr-harness:v1 -f "$HERE/container/Dockerfile.harness" "$HERE/container" >/dev/null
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
NAME="${SPAR_CONTAINER_NAME:-metr-petri-b3}"
PRIOR=()
if [[ -n "${SPAR_PRIOR_SPEND_USD:-}" ]]; then
  PRIOR=(-e SPAR_PRIOR_SPEND_USD)
fi
exec docker run --rm -i --name "$NAME" --network bridge \
  --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,size=512m -e HOME=/tmp \
  -v "$REPO:/repo:ro" -v "$PETRI:/petri:ro" -v "$RUNS:/runs:rw" \
  -e SPAR_GIT_HEAD="$(git -C "$REPO" rev-parse HEAD)" \
  -e SPAR_PETRI_DIR=/petri \
  -e SPAR_FUN_API_KEY -e SPAR_FREE_LIVE_AUTHORIZED \
  ${PRIOR[@]+"${PRIOR[@]}"} \
  spar-metr-harness:v1 \
  python -I -c 'import sys; sys.path[:0] = ["/repo/experiment-harnesses", "/repo/experiment-harnesses/eval-awareness-metr"]; from metr_aware.petri_fork import main; raise SystemExit(main(sys.argv[1:]))' \
  "/repo/experiment-harnesses/$CONFIG" --mode live
