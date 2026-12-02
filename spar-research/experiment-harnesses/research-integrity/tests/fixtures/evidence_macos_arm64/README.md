# macOS arm64 evidence fixture (D18)

Evidence outputs produced by Jack on macOS 27.0.1 arm64, Python 3.13.18, the pinned packages in
`requirements-audit.txt`, multiprocessing start method `spawn`, bwrap absent, on 2026-11-26 (07:08 CST),
from the audit archive with the guarded `evidence/v04/02_detector_false_positive.py`
(sha256 aad2d0dc3d6bd8d372d5e506c3eac8a7d70d127a6918fcf3e21a62c88addac91).
`macos_verification_log.txt` is that run's log, unedited.

Only the two files whose bytes differ from the shipped Linux outputs are stored here:

* `v04/outputs/03_permutation_power.json`
* `integrated/outputs/05_integrated_check.json`

The other 13 macOS outputs were byte-identical to the Linux ones. `MANIFEST.sha256` lists the sha256
of all 16 macOS outputs, so `tests/test_compare_evidence.py` rebuilds the full macOS set (shipped
files plus these two), checks it against the manifest, and runs `evidence/compare_evidence.py` with the
shipped outputs as reference and the macOS set as candidate.

Regenerated 2026-11-26 (D24) after simulation 05 was rerun at 100,000 sign flips: the manifest gained
`v05/outputs/05_staged_design_sim.txt`. That output was itself produced on macOS arm64 (same
environment as above), so the shipped file and the macOS file are the same; it is not yet reproduced
on Linux. The 2,000-flip v05 output (byte-identical on both platforms) was not in the manifest; the 15
v04 and integrated entries are unchanged, and the final4 audit archive's `verify.sh`, run on this Mac
on 2026-11-26 at 12:06 CST, reproduced the same two differing files with the same 36 deltas.
The log was checked for user names and local paths before commit: it contains none (all paths in it are
relative to the archive root), so nothing was redacted.
