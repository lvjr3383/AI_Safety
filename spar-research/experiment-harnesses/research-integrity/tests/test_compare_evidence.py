"""evidence/compare_evidence.py: cross-platform evidence comparison (DEVIATIONS D18)."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RI = Path(__file__).resolve().parent.parent
EVIDENCE = RI / "evidence"
SCRIPT = EVIDENCE / "compare_evidence.py"
MAC = RI / "tests" / "fixtures" / "evidence_macos_arm64"
F03 = "v04/outputs/03_permutation_power.json"
F05 = "integrated/outputs/05_integrated_check.json"


def _run(ref, cand):
    p = subprocess.run([sys.executable, str(SCRIPT), str(ref), str(cand)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def _copy_outputs(dst):
    for out in sorted(EVIDENCE.glob("*/outputs")):                       # v04, integrated, v05
        shutil.copytree(out, dst / out.parent.name / "outputs")
    return dst


def _edit_json(root, rel, fn):
    p = root / rel
    d = json.loads(p.read_text())
    fn(d)
    p.write_text(json.dumps(d, indent=1))


@pytest.fixture()
def linux_copy(tmp_path):
    return _copy_outputs(tmp_path / "cand")


@pytest.fixture()
def mac_set(tmp_path):
    d = _copy_outputs(tmp_path / "mac")
    for rel in (F03, F05):
        shutil.copyfile(MAC / rel, d / rel)
    for line in (MAC / "MANIFEST.sha256").read_text().splitlines():
        digest, rel = line.split()
        assert hashlib.sha256((d / rel).read_bytes()).hexdigest() == digest, rel
    return d


def test_identical_sets_pass(linux_copy):
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 0, out
    assert "within tolerance 0, failures 0 -> PASS" in out


def test_linux_reference_vs_macos_candidate_passes_and_lists_every_delta(mac_set):
    rc, out = _run(EVIDENCE, mac_set)
    assert rc == 0, out
    within = [l for l in out.splitlines() if l.startswith("WITHIN ")]
    assert "FAIL" not in out.replace("-> PASS", "")
    assert len(within) == 36
    assert all(" delta " in l for l in within)
    assert sum(F05 in l for l in within) == 4
    for field in ("B/chi2_p", "B/corr_u_mu", "B/lag1", "B/same_packet_corr"):
        assert any(f"{F05} :: {field} ::" in l for l in within), field
    assert sum(F03 in l for l in within) == 32
    assert sum(l.split(" :: ")[1].endswith("/w_seed_t") for l in within) == 24
    assert sum(l.split(" :: ")[1].endswith("/true_effect") for l in within) == 7
    cov = [l for l in within if "/cov_seed_boot ::" in l]
    assert len(cov) == 1 and "reference 0.932 candidate 0.93175 delta -2.500e-04 (tolerance 0.001)" in cov[0]


def test_ordinary_float_outside_1e9_fails(linux_copy):
    _edit_json(linux_copy, F05, lambda d: d["B"].__setitem__("chi2_p", d["B"]["chi2_p"] + 2e-9))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1
    assert f"FAIL   {F05} :: B/chi2_p ::" in out and "-> FAIL" in out


def test_rate_field_outside_0001_fails_and_inside_passes(linux_copy):
    key = next(iter(json.loads((EVIDENCE / F03).read_text())))
    _edit_json(linux_copy, F03, lambda d: d[key].__setitem__("cov_seed_boot", d[key]["cov_seed_boot"] + 0.0009))
    assert _run(EVIDENCE, linux_copy)[0] == 0
    _edit_json(linux_copy, F03, lambda d: d[key].__setitem__("cov_seed_boot", d[key]["cov_seed_boot"] + 0.0003))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1 and f"{key}/cov_seed_boot" in out and "(tolerance 0.001)" in out


def test_rate_tolerance_is_not_applied_to_other_fields(linux_copy):
    key = next(iter(json.loads((EVIDENCE / F03).read_text())))
    _edit_json(linux_copy, F03, lambda d: d[key].__setitem__("mean_estimate", d[key]["mean_estimate"] + 1e-4))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1 and f"{key}/mean_estimate" in out and "(tolerance 1e-09)" in out


def test_non_numeric_difference_fails(linux_copy):
    _edit_json(linux_copy, F05, lambda d: d["C"]["uniform"]["20"].__setitem__("count", "0"))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1 and "C/uniform/20/count" in out and "must match exactly" in out


def test_boolean_is_not_treated_as_number(linux_copy):
    _edit_json(linux_copy, F05, lambda d: d["A"].__setitem__("helper_mismatch", False))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1 and "A/helper_mismatch" in out


def test_missing_key_and_missing_file_fail(linux_copy):
    _edit_json(linux_copy, F05, lambda d: d.pop("E"))
    (linux_copy / "v04/outputs/04_cost_model.txt").unlink()
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1
    assert "E :: key missing in candidate" in out
    assert "v04/outputs/04_cost_model.txt :: <root> :: file missing in candidate" in out


def test_extra_file_fails(linux_copy):
    (linux_copy / "v04/outputs/extra.txt").write_text("x\n")
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1 and "file only in candidate" in out


def test_text_and_csv_changes_fail(linux_copy):
    p = linux_copy / "v04/outputs/03_permutation_power.txt"
    p.write_text(p.read_text().replace("0.", "0.9", 1))
    c = linux_copy / "integrated/outputs/cost_table_caps.csv"
    lines = c.read_text().splitlines(keepends=True)
    cells = lines[1].split(",")
    cells[0] = cells[0] + "X"
    lines[1] = ",".join(cells)
    c.write_text("".join(lines))
    rc, out = _run(EVIDENCE, linux_copy)
    assert rc == 1
    assert "v04/outputs/03_permutation_power.txt :: line" in out
    assert "integrated/outputs/cost_table_caps.csv :: row 1/" in out


def test_empty_reference_never_passes(tmp_path, linux_copy):
    (tmp_path / "empty").mkdir()
    rc, out = _run(tmp_path / "empty", linux_copy)
    assert rc == 1 and "no evidence files found" in out


def test_02_main_guard_keeps_spawn_reimport_side_effect_free(tmp_path):
    """Under 'spawn' each worker re-imports the main script as __mp_main__; that import must not
    start the simulation (D18)."""
    work = tmp_path / "v04"
    shutil.copytree(EVIDENCE / "v04", work, ignore=shutil.ignore_patterns("outputs", "__pycache__"))
    (work / "outputs").mkdir()
    code = "import runpy; runpy.run_path('02_detector_false_positive.py', run_name='__mp_main__')"
    p = subprocess.run([sys.executable, "-c", code], cwd=work, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    assert p.stdout == "" and list((work / "outputs").iterdir()) == []
