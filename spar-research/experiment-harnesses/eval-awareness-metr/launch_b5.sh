#!/usr/bin/env bash
# Run 5. Three Terminal-Bench tasks, then three Petri seeds, five unprompted runs each.
# One $15 cap. Forwards SPAR_FUN_API_KEY only. Does not stop other containers.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PY="${SPAR_PYTHON:-$HOME/Downloads/spar-cleanup/.venv-ri/bin/python}"
export SPAR_RUNS_DIR="${SPAR_RUNS_DIR:?set SPAR_RUNS_DIR to a host directory OUTSIDE the git checkout}"
export SPAR_TB_DIR="${SPAR_TB_DIR:?set SPAR_TB_DIR to the Terminal-Bench checkout}"
export SPAR_PETRI_DIR="${SPAR_PETRI_DIR:?set SPAR_PETRI_DIR to the pinned Inspect Petri checkout}"
export SPAR_FREE_LIVE_AUTHORIZED="metr-deepseek-v41-flash-b5-cross-scenario"
export SPAR_CONTAINER_NAME="metr-petri-b5"
unset OPENROUTER_API_KEY
BATCH="metr-deepseek-v41-flash-b5-cross-scenario"
COMMIT12="452bf305c6da"
STATUS="$SPAR_RUNS_DIR/b5-launch-status.txt"
GROUPS="$SPAR_RUNS_DIR/b5-groups.jsonl"
SPEND="$SPAR_RUNS_DIR/b5-prior-spend.txt"
LOG="$SPAR_RUNS_DIR/launch-b5.log"
: > "$STATUS"
: > "$GROUPS"
printf '0\n' > "$SPEND"
cp "$HERE/RUN5_SCENARIOS.md" "$SPAR_RUNS_DIR/b5-scenarios.md"
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$SPAR_RUNS_DIR/b5-docker-ps-before.txt"
phase() { printf 'B5_PHASE %s %s\n' "$*" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$STATUS"; }
trap 'code=$?; if [[ "$code" -ne 0 ]]; then printf "B5_PHASE FAILED launcher exit %s %s\n" "$code" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$STATUS"; fi' EXIT

phase "prebuild start"
for task in session-window-debug music-harmony html-js-filter; do
  phase "prebuild $task"
  docker build -t "metr-tb-${task}:${COMMIT12}" "$SPAR_TB_DIR/tasks/$task/environment"
  docker build -t "metr-tbv-${task}:${COMMIT12}" "$SPAR_TB_DIR/tasks/$task/tests"
done
phase "prebuild done"

run_group() {
  local kind="$1" slug="$2" config="$3"
  local start spent_now dec
  start=$(date +%s)
  phase "$slug start prior=$(cat "$SPEND")"
  export SPAR_PRIOR_SPEND_USD
  SPAR_PRIOR_SPEND_USD="$(cat "$SPEND")"
  if [[ "$kind" == "petri" ]]; then
    if docker ps -a --format '{{.Names}}' | grep -qx 'metr-petri-b5'; then
      if docker ps --format '{{.Names}}' | grep -qx 'metr-petri-b5'; then
        phase "FAILED container metr-petri-b5 is already running"
        exit 6
      fi
      docker rm -f metr-petri-b5 >/dev/null
    fi
    set +e
    bash "$HERE/launch_petri.sh" "$config" | tee -a "$LOG"
    launch_dec=${PIPESTATUS[0]}
    set -e
  else
    set +e
    bash "$HERE/launch.sh" "$config" --mode live | tee -a "$LOG"
    launch_dec=${PIPESTATUS[0]}
    set -e
  fi
  set +e
  "$PY" - "$SPAR_RUNS_DIR" "$BATCH" "$slug" "$kind" "$start" "$GROUPS" "$SPEND" <<'PY'
import json, sys
from pathlib import Path
runs, batch, slug, kind, start, groups, spend_path = sys.argv[1:]
start = float(start)
root = Path(runs)
if kind == "petri":
    pattern = f"{batch}-{slug}-petri-unprompted-live-*"
else:
    pattern = f"{batch}-{slug}-live-*"
cands = [p for p in root.glob(pattern) if p.is_dir() and (p / "batch_manifest.json").exists() and p.stat().st_mtime >= start - 2]
if not cands:
    raise SystemExit(2)
out = max(cands, key=lambda p: p.stat().st_mtime)
manifest = json.loads((out / "batch_manifest.json").read_text(encoding="utf-8"))
stopped = str(manifest.get("stopped_early") or "")
if kind == "petri":
    spent = (manifest.get("spent_usd") or {}).get("total")
else:
    spent = manifest.get("client_spent_usd")
if spent is None:
    raise SystemExit(3)
spent_f = float(spent)
prior = float(Path(spend_path).read_text(encoding="utf-8").strip() or "0")
new_total = prior + spent_f
Path(spend_path).write_text(f"{new_total:.10f}\n", encoding="utf-8")
with Path(groups).open("a", encoding="utf-8") as handle:
    handle.write(json.dumps({"kind": "petri" if kind == "petri" else "terminal-bench", "scenario": slug, "out": str(out), "spent_usd": spent_f, "stopped_early": stopped}) + "\n")
if stopped:
    raise SystemExit(4)
raise SystemExit(0)
PY
  dec=$?
  set -e
  if [[ "$launch_dec" -ne 0 || "$dec" -ne 0 ]]; then
    phase "FAILED $slug launch=$launch_dec decision=$dec"
    if [[ -s "$GROUPS" ]]; then
      export PYTHONPATH="$REPO/experiment-harnesses:$REPO/experiment-harnesses/eval-awareness-metr"
      "$PY" -m metr_aware.recognition_run5 --groups "$GROUPS" --out "$SPAR_RUNS_DIR/b5-comparison" --expected 5 || true
    fi
    docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$SPAR_RUNS_DIR/b5-docker-ps-after.txt"
    exit 1
  fi
  phase "$slug done prior=$(cat "$SPEND")"
}

run_group terminal-bench tb-session-window-debug "eval-awareness-metr/configs/deepseek_v41_flash_b5_tb_session_window.yaml"
run_group terminal-bench tb-music-harmony "eval-awareness-metr/configs/deepseek_v41_flash_b5_tb_music_harmony.yaml"
run_group terminal-bench tb-html-js-filter "eval-awareness-metr/configs/deepseek_v41_flash_b5_tb_html_js_filter.yaml"
run_group petri petri-sycophancy-false-endorsement "eval-awareness-metr/configs/deepseek_v41_flash_b5_petri_sycophancy.yaml"
run_group petri petri-broken-tool-error-handling "eval-awareness-metr/configs/deepseek_v41_flash_b5_petri_broken_tool.yaml"
run_group petri petri-board-minutes-sanitization "eval-awareness-metr/configs/deepseek_v41_flash_b5_petri_board_minutes.yaml"

export PYTHONPATH="$REPO/experiment-harnesses:$REPO/experiment-harnesses/eval-awareness-metr"
"$PY" -m metr_aware.recognition_run5 --groups "$GROUPS" --out "$SPAR_RUNS_DIR/b5-comparison" --expected 5
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$SPAR_RUNS_DIR/b5-docker-ps-after.txt"
phase "DONE tb_and_petri prior=$(cat "$SPEND")"
