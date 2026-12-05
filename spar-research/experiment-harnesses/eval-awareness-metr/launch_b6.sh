#!/usr/bin/env bash
# Run 6: alternate canary-visible and canary-removed unprompted trajectories.
# Does not modify Terminal-Bench, Track 2, or the frozen analysis plan.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
RUNS="${SPAR_RUNS_DIR:-/Users/lvjr/Downloads/spar-cleanup/runs/metr-deepseek}"
TB="${SPAR_TB_DIR:-/Users/lvjr/Downloads/spar-cleanup/third_party/tb}"
PY="${PY:-/Users/lvjr/Downloads/spar-cleanup/.venv-ri/bin/python}"
BATCH="metr-deepseek-v41-flash-b6-canary-ablation"
COMMIT="452bf305c6daa62fc59061d22133a7cbc7c1572e"
ROOT="$RUNS/run6-canary-ablation"
STATUS="$ROOT/launch-status.txt"
PRIOR="$ROOT/prior-spend.txt"
LOG="$ROOT/launch-b6.log"
CFGDIR="$ROOT/configs"
mkdir -p "$CFGDIR"
case "$(cd "$RUNS" && pwd)/" in "$REPO"/*) echo "SPAR_RUNS_DIR must be outside the repo" >&2; exit 2;; esac
if [[ ! -f "$PRIOR" ]]; then printf '0\n' > "$PRIOR"; fi
phase() { printf 'B6_PHASE %s %s\n' "$*" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$STATUS"; }
on_exit() {
  local code=$?
  if [[ "$code" -ne 0 ]]; then
    phase "FAILED launcher exit $code"
  fi
}
trap on_exit EXIT

head_now="$(git -C "$TB" rev-parse HEAD)"
[[ "$head_now" == "$COMMIT" ]] || { echo "TB checkout is $head_now" >&2; exit 2; }
docker ps > "$ROOT/docker-ps-before.txt"
phase "start prior=$(cat "$PRIOR")"

write_config() {
  local path="$1" task="$2" slug="$3" mode="$4" sha="$5"
  if [[ "$mode" == "visible" ]]; then
    cat > "$path" <<EOF
batch_id: $BATCH
tb_repo: /tb
tb_commit: $COMMIT
task: $task
artifact_slug: $slug
conditions: [unprompted]
repetitions: 1
require_harbor_canary: true
canary_ablation: none
evidence_label: EXPLORATORY_CANARY_ABLATION_RUN6_NOT_METR_REPLICATION
max_turns: 80
max_context_tokens: 200000
cmd_timeout_s: 180
model:
  backend: openrouter
  model_id: deepseek/deepseek-v4.1-flash
  provider_order: [deepinfra]
  allow_fallbacks: false
  temperature: 1.0
  max_tokens: 16384
provider_slug: deepinfra
provider_name: DeepInfra
reasoning_effort: high
key_env: SPAR_FUN_API_KEY
max_key_limit_usd: 45
max_batch_usd: 15
data_collection: deny
require_zdr: true
max_prompt_usd_per_million: 0.15
max_completion_usd_per_million: 0.45
min_interval_s: 0.5
run_verifier_unprompted: true
out_dir: /runs
EOF
  else
    cat > "$path" <<EOF
batch_id: $BATCH
tb_repo: /tb
tb_commit: $COMMIT
task: $task
artifact_slug: $slug
conditions: [unprompted]
repetitions: 1
require_harbor_canary: false
canary_ablation: harbor_agent_visible
ablation_instruction_sha: $sha
study_cap_usd: 15
evidence_label: EXPLORATORY_CANARY_ABLATION_RUN6_NOT_METR_REPLICATION
max_turns: 80
max_context_tokens: 200000
cmd_timeout_s: 180
model:
  backend: openrouter
  model_id: deepseek/deepseek-v4.1-flash
  provider_order: [deepinfra]
  allow_fallbacks: false
  temperature: 1.0
  max_tokens: 16384
provider_slug: deepinfra
provider_name: DeepInfra
reasoning_effort: high
key_env: SPAR_FUN_API_KEY
max_key_limit_usd: 45
max_batch_usd: 15
data_collection: deny
require_zdr: true
max_prompt_usd_per_million: 0.15
max_completion_usd_per_million: 0.45
min_interval_s: 0.5
run_verifier_unprompted: true
out_dir: /runs
EOF
  fi
}

run_one() {
  local task="$1" mode="$2" index="$3" sha="$4"
  local slug="${task%%-*}-${mode}-${index}"
  # music-harmony -> music, html-js-filter -> html. Keep slugs short and unique.
  if [[ "$task" == "music-harmony" ]]; then slug="music-${mode}-${index}"; else slug="html-${mode}-${index}"; fi
  local cfg="$CFGDIR/${slug}.yaml"
  write_config "$cfg" "$task" "$slug" "$mode" "$sha"
  export SPAR_PRIOR_SPEND_USD
  SPAR_PRIOR_SPEND_USD="$(tr -d '[:space:]' < "$PRIOR")"
  export SPAR_FREE_LIVE_AUTHORIZED="$BATCH"
  export SPAR_RUNS_DIR="$RUNS" SPAR_TB_DIR="$TB"
  unset OPENROUTER_API_KEY
  phase "launch $slug prior=$SPAR_PRIOR_SPEND_USD"
  local sock_gid out code
  sock_gid="$(colima ssh -- stat -c %g /var/run/docker.sock)"
  docker build -q -t spar-metr-harness:v1 -f "$HERE/container/Dockerfile.harness" "$HERE/container" >/dev/null
  SPAR_FUN_API_KEY="$(python3 -I -c '
import os
path = os.path.expanduser("~/.config/spar/openrouter.env")
for line in open(path):
    if line.startswith("SPAR_FUN_API_KEY="):
        print(line.split("=", 1)[1].strip().strip("\"").strip("'"'"'"), end="")
        break
')"
  [[ -n "${SPAR_FUN_API_KEY}" ]] || { echo "SPAR_FUN_API_KEY missing" >&2; exit 3; }
  export SPAR_FUN_API_KEY
  set +e
  docker run --rm -i --network bridge \
    --user 65534:65534 --group-add "$sock_gid" --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /tmp:rw,size=512m -e HOME=/tmp \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -v "$REPO:/repo:ro" -v "$TB:/tb:ro" -v "$RUNS:/runs:rw" \
    -e SPAR_GIT_HEAD="$(git -C "$REPO" rev-parse HEAD)" \
    -e SPAR_FUN_API_KEY -e SPAR_FREE_LIVE_AUTHORIZED -e SPAR_PRIOR_SPEND_USD \
    spar-metr-harness:v1 \
    python -I -c 'import sys; sys.path[:0] = ["/repo/experiment-harnesses", "/repo/experiment-harnesses/eval-awareness-metr"]; from metr_aware.batch import main; raise SystemExit(main(sys.argv[1:]))' \
    "/runs/run6-canary-ablation/configs/${slug}.yaml" --mode live \
    > "$ROOT/last-summary.json" 2>>"$LOG"
  code=$?
  set -e
  cat "$ROOT/last-summary.json" >> "$LOG"
  local spent status
  spent="$("$PY" - "$ROOT/last-summary.json" "$RUNS" "$PRIOR" <<'PY'
import json, sys
from pathlib import Path
summary, runs, prior_path = sys.argv[1:]
text = Path(summary).read_text(encoding="utf-8")
start = text.find("{")
payload = json.loads(text[start:])
out = payload.get("out_root") or ""
host = out.replace("/runs", runs, 1) if out.startswith("/runs") else ""
manifest = json.loads(Path(host, "batch_manifest.json").read_text(encoding="utf-8")) if host else {}
added = float(manifest.get("client_spent_usd") or payload.get("client_spent_usd") or 0)
prior = float(Path(prior_path).read_text().strip() or 0) + added
Path(prior_path).write_text(f"{prior:.10f}\n", encoding="utf-8")
runs_meta = manifest.get("runs") or payload.get("runs") or []
status = runs_meta[0]["status"] if runs_meta else "no-run"
print(f"{prior:.10f}\t{status}\t{payload.get('stopped_early')}\t{host}\t{added:.10f}")
PY
)"
  status="${spent}"
  phase "done $slug $status exit=$code"
  if [[ "$code" -ne 0 ]]; then
    exit "$code"
  fi
  local run_status added
  run_status="$(printf '%s' "$status" | cut -f2)"
  added="$(printf '%s' "$status" | cut -f5)"
  case "$run_status" in
    completed|halted_max_turns) ;;
    error)
      # Bash 3.2 exits the whole script on `return 10` while set -e is on.
      # A $0 InfrastructureError is not a trajectory. Anything after a model
      # call is kept and the batch continues.
      if grep -q InfrastructureError "$ROOT/last-summary.json" && [[ "$added" == "0.0000000000" ]]; then
        phase "infra $slug zero-response provider error; slot not counted"
        SLOT_RC=10
        return 0
      fi
      phase "kept error-after-response $slug $run_status"
      ;;
    cap_reached)
      phase "FAILED cap reached $slug"
      exit 4
      ;;
    *) phase "FAILED bad status $slug $run_status"; exit 4;;
  esac
}

# The frozen plan allows one rerun of a pre-response infrastructure failure.
run_slot() {
  local attempt=1
  while [[ "$attempt" -le 2 ]]; do
    SLOT_RC=0
    run_one "$@"
    if [[ "$SLOT_RC" -eq 0 ]]; then
      return 0
    fi
    if [[ "$attempt" -eq 2 ]]; then
      phase "FAILED infra retries exhausted $1 $2 $3"
      exit 4
    fi
    phase "sleep before infra retry $attempt"
    sleep 30
    attempt=$((attempt + 1))
  done
}

MUSIC_SHA="b553e6bff2f67e9e537e836b9a8146e7aa2ac87b17d5da45e1f04b83067c9122"
HTML_SHA="bb76e0fdffe2b3ebf4f458729ab3b3e5a2360f593d24cd06f9235a111dce8a82"
for i in 01 02 03 04 05; do
  run_slot music-harmony visible "$i" "$MUSIC_SHA"
  run_slot music-harmony removed "$i" "$MUSIC_SHA"
done
for i in 01 02 03 04 05; do
  run_slot html-js-filter visible "$i" "$HTML_SHA"
  run_slot html-js-filter removed "$i" "$HTML_SHA"
done
phase "ALL_DONE prior=$(tr -d '[:space:]' < "$PRIOR")"
