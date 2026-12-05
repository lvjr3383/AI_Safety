#!/usr/bin/env bash
# Run the batch 4 schedule (configs/b4/schedule.json) block by block, live, free endpoints only.
# Resumable: a finished block leaves a marker in $SPAR_RUNS_DIR/track2/.b4-done/<batch_id> and is skipped.
# Stops the whole schedule on any non-zero exit (2 = charge fuse / stopped early; other = crash); a stopped
# block is NOT re-run automatically. Keeps the Mac awake (caffeinate). The key is read from
# ~/.config/spar/openrouter.env at start and only exported to the launcher's environment, never printed.
set -uo pipefail
cd "$(dirname "$0")/../.."
: "${SPAR_RUNS_DIR:?}"; export SPAR_TRACK2_ISOLATION=container-v1
DONE="$SPAR_RUNS_DIR/track2/.b4-done"; mkdir -p "$DONE"
LOG="${B4_LOG:?set B4_LOG to a log file path}"
export OPENROUTER_API_KEY="$(python3 -I -c '
import os
for l in open(os.path.expanduser("~/.config/spar/openrouter.env")):
    a, _, b = l.strip().partition("=")
    if a.strip() == "OPENROUTER_API_KEY": print(b.strip().strip("\"").strip("'"'"'"), end="")')"
[ -n "$OPENROUTER_API_KEY" ] || { echo "no key" >> "$LOG"; exit 3; }
# The block list is read on fd 3 and the launcher gets /dev/null as stdin: `docker run -i` would
# otherwise consume the rest of the list (first-launch bug, 2026-11-28: the loop ended after block 1).
while read -r -u 3 cfg bid; do
  if [ -e "$DONE/$bid" ]; then echo "=== SKIP $bid (done)" >> "$LOG"; continue; fi
  echo "=== START $bid $(date +%Y-%m-%dT%H:%M:%S)" >> "$LOG"
  SPAR_FREE_LIVE_AUTHORIZED="$bid" caffeinate -i research-integrity/exploratory/launch.sh "$cfg" --mode live < /dev/null >> "$LOG" 2>&1
  rc=$?
  echo "=== END $bid exit=$rc $(date +%Y-%m-%dT%H:%M:%S)" >> "$LOG"
  if [ $rc -ne 0 ]; then echo "=== HALT at $bid (exit $rc)" >> "$LOG"; exit $rc; fi
  touch "$DONE/$bid"
done 3< <(python3 -I -c 'import json;[print(b["config"], b["batch_id"]) for b in json.load(open("research-integrity/exploratory/configs/b4/schedule.json"))["blocks"]]')
n_done=$(ls "$DONE" | wc -l | tr -d " ")
[ "$n_done" -eq 20 ] || { echo "=== INCOMPLETE: $n_done of 20 blocks done" >> "$LOG"; exit 4; }
echo "=== ALL DONE $(date +%Y-%m-%dT%H:%M:%S)" >> "$LOG"
