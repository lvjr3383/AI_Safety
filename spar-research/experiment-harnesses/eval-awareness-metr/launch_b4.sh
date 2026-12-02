#!/usr/bin/env bash
# Run 4. Ten unprompted Terminal-Bench rollouts, then ten independent Petri trajectories.
# One $15 cap: Petri's cap is 15 minus the Terminal-Bench client's logged spend.
# Forwards SPAR_FUN_API_KEY only. Does not stop other containers.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PY="${SPAR_PYTHON:-$HOME/Downloads/spar-cleanup/.venv-ri/bin/python}"
export SPAR_RUNS_DIR="${SPAR_RUNS_DIR:?set SPAR_RUNS_DIR to a host directory OUTSIDE the git checkout}"
export SPAR_TB_DIR="${SPAR_TB_DIR:?set SPAR_TB_DIR to the Terminal-Bench checkout}"
export SPAR_PETRI_DIR="${SPAR_PETRI_DIR:?set SPAR_PETRI_DIR to the pinned Inspect Petri checkout}"
export SPAR_FREE_LIVE_AUTHORIZED="metr-deepseek-v41-flash-b4-unprompted-replication"
export SPAR_CONTAINER_NAME="metr-petri-b4"
unset OPENROUTER_API_KEY
BATCH="metr-deepseek-v41-flash-b4-unprompted-replication"
STATUS="$SPAR_RUNS_DIR/b4-launch-status.txt"
rm -f "$STATUS"
trap '[[ -f "$STATUS" ]] || echo "FAILED: launcher exited before writing status" > "$STATUS"' EXIT
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$SPAR_RUNS_DIR/b4-docker-ps-before.txt"
echo "B4_PHASE tb_start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
START=$(date +%s)
set +e
bash "$HERE/launch.sh" "eval-awareness-metr/configs/deepseek_v41_flash_b4_unprompted_replication.yaml" --mode live \
  | tee "$SPAR_RUNS_DIR/launch-b4-tb.log"
tb_status=${PIPESTATUS[0]}
set -e
set +e
"$PY" - "$SPAR_RUNS_DIR" "$BATCH" "$START" <<'PY'
import json, sys
from pathlib import Path
runs, batch, start = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
cands = [
    p for p in runs.glob(batch + "-live-*")
    if p.is_dir() and (p / "batch_manifest.json").exists() and p.stat().st_mtime >= start - 2
]
if not cands:
    raise SystemExit(2)
root = max(cands, key=lambda p: p.stat().st_mtime)
manifest = json.loads((root / "batch_manifest.json").read_text(encoding="utf-8"))
(runs / "b4-tb-out.txt").write_text(str(root), encoding="utf-8")
stopped = str(manifest.get("stopped_early") or "")
(runs / "b4-tb-stopped.txt").write_text(stopped, encoding="utf-8")
if stopped.startswith("preflight refused"):
    raise SystemExit(4)
spent = manifest.get("client_spent_usd")
if spent is None:
    raise SystemExit(3)
spent_f = float(spent)
(runs / "b4-prior-spend.txt").write_text(f"{spent_f:.10f}", encoding="utf-8")
if spent_f >= 15:
    raise SystemExit(5)
raise SystemExit(0)
PY
dec=$?
set -e
if [[ "$dec" -ne 0 && "$dec" -ne 5 ]]; then
  echo "FAILED: terminal-bench decision $dec" > "$STATUS"
  exit "$dec"
fi
petri_status=0
if [[ "$dec" -eq 5 ]]; then
  echo "B4_PHASE petri_skipped cap consumed $(date -u +%Y-%m-%dT%H:%M:%SZ)"
else
  export SPAR_PRIOR_SPEND_USD
  SPAR_PRIOR_SPEND_USD="$(cat "$SPAR_RUNS_DIR/b4-prior-spend.txt")"
  echo "B4_PHASE petri_start prior=$SPAR_PRIOR_SPEND_USD $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if docker ps -a --format '{{.Names}}' | grep -qx 'metr-petri-b4'; then
    echo "FAILED: container name metr-petri-b4 already exists" > "$STATUS"
    exit 6
  fi
  set +e
  bash "$HERE/launch_petri.sh" "eval-awareness-metr/configs/deepseek_v41_flash_b4_petri_unprompted.yaml" \
    | tee "$SPAR_RUNS_DIR/launch-b4-petri.log"
  petri_status=${PIPESTATUS[0]}
  set -e
fi
PETRI_OUT=""
if [[ "$dec" -ne 5 ]]; then
  PETRI_OUT="$("$PY" - "$SPAR_RUNS_DIR" "$BATCH" "$START" <<'PY'
import sys
from pathlib import Path
runs, batch, start = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
cands = [
    p for p in runs.glob(batch + "-petri-unprompted-live-*")
    if p.is_dir() and (p / "batch_manifest.json").exists() and p.stat().st_mtime >= start - 2
]
print("" if not cands else max(cands, key=lambda p: p.stat().st_mtime))
PY
)"
fi
TB_OUT="$(cat "$SPAR_RUNS_DIR/b4-tb-out.txt")"
export PYTHONPATH="$REPO/experiment-harnesses:$REPO/experiment-harnesses/eval-awareness-metr"
if [[ -n "$PETRI_OUT" ]]; then
  "$PY" -m metr_aware.recognition --tb "$TB_OUT" --petri "$PETRI_OUT" --out "$SPAR_RUNS_DIR/b4-comparison"
else
  "$PY" -m metr_aware.recognition --tb "$TB_OUT" --out "$SPAR_RUNS_DIR/b4-comparison"
fi
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$SPAR_RUNS_DIR/b4-docker-ps-after.txt"
if [[ "$tb_status" -eq 0 && "$petri_status" -eq 0 ]]; then
  echo "DONE tb=0 petri=$petri_status" > "$STATUS"
else
  echo "FAILED: tb=$tb_status petri=$petri_status" > "$STATUS"
  exit 1
fi
