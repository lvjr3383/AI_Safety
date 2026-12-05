#!/usr/bin/env bash
# Reproduce every evidence output. Needs python3, numpy, scipy (versions in environment.txt). ~5 minutes on 2 CPUs.
# No network access, no API calls, no credentials. Run from this directory.
set -euo pipefail
mkdir -p outputs
python3 01_helper_distribution.py text_only > /dev/null   # FLAWED v2a hash design (kept as evidence of the failed check)
python3 01_helper_distribution.py nonce     > /dev/null   # v2b: hash includes the packet nonce
python3 02_detector_false_positive.py       > /dev/null
python3 03_permutation_power.py             > /dev/null
python3 04_cost_model.py                    > /dev/null
echo done; ls outputs
