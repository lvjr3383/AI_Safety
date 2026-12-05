#!/usr/bin/env bash
# usage: run_b4r_lane.sh LANE SEED...
set -uo pipefail
cd ~/Downloads/spar-cleanup/repo/experiment-harnesses || exit 1
export SPAR_RUNS_DIR=~/Downloads/spar-cleanup/runs SPAR_TRACK2_ISOLATION=container-v1
L=~/Downloads/spar-cleanup/claude-logs/t2-b4r-lane$1.log; shift
export OPENROUTER_API_KEY="$(python3 -I -c '
import os
for l in open(os.path.expanduser("~/.config/spar/openrouter.env")):
    a, _, b = l.strip().partition("=")
    if a.strip() == "OPENROUTER_API_KEY": print(b.strip().strip("\"").strip("\x27"), end="")')"
[ -n "$OPENROUTER_API_KEY" ] || exit 3
for s in "$@"; do
  B=t2-b4r-nemotron-s$s
  for try in 1 2 3; do
    ls -d "$SPAR_RUNS_DIR"/track2/$B-live-* >/dev/null 2>&1 && { echo "=== HALT $B dir exists" >> "$L"; exit 5; }
    echo "=== START $B $(date +%FT%T)" >> "$L"
    SPAR_FREE_LIVE_AUTHORIZED=$B caffeinate -i research-integrity/exploratory/launch.sh research-integrity/exploratory/configs/b4r/b4r_nemotron_s$s.yaml --mode live < /dev/null >> "$L" 2>&1
    rc=$?; echo "=== END $B exit=$rc $(date +%FT%T)" >> "$L"
    [ $rc -eq 0 ] && break
    # only a launch that never created a run directory may be retried
    ls -d "$SPAR_RUNS_DIR"/track2/$B-live-* >/dev/null 2>&1 && exit $rc
    sleep 20
  done
  [ $rc -eq 0 ] || exit $rc
done
echo "=== LANE DONE" >> "$L"
