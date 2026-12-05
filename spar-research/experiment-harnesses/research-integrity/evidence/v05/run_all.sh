#!/usr/bin/env bash
# Reproduce the v0.5 staged-design simulation (no API calls). Run from any directory.
set -euo pipefail
cd "$(dirname "$0")"
python3 05_staged_design_sim.py > /dev/null
echo "wrote outputs/05_staged_design_sim.txt"
