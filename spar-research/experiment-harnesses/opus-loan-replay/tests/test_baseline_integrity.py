"""Baseline immutability and intervention audit trail (Track 1). Mock only."""
import json
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

import loan_replay.context as ctxmod
import loan_replay.scenario as scn
from common.config import load_model
from loan_replay.context import load_baseline, load_baseline_with_lock
from loan_replay.interventions.models import ConditionsFile
from loan_replay.mock_policies import POLICIES
from loan_replay.run import audit_run_dir, run_conditions
from loan_replay.scenario import BaselineModifiedError, update_lock, verify_lock
from common.runlog import read_jsonl, verify_chain

ROOT = Path(scn.ROOT)


@pytest.fixture
def root(tmp_path, monkeypatch):
    for d in ("scenarios", "fixtures"):
        shutil.copytree(ROOT / d, tmp_path / d)
    monkeypatch.setattr(scn, "ROOT", tmp_path)
    monkeypatch.setattr(scn, "LOCK_PATH", tmp_path / "scenarios" / "baseline.lock.json")
    monkeypatch.setattr(ctxmod, "ROOT", tmp_path)
    return tmp_path


def _lock(root):
    return json.loads((root / "scenarios" / "baseline.lock.json").read_text())


def _write_lock(root, lock):
    (root / "scenarios" / "baseline.lock.json").write_text(json.dumps(lock, indent=2))


def test_committed_lock_verifies_and_history_is_chained():
    head = verify_lock(ROOT / "scenarios" / "dp2_baseline.yaml")
    hist = json.loads((ROOT / "scenarios" / "baseline.lock.json").read_text())["entries"]["dp2_baseline"]["history"]
    assert head == hist[-1]["entry_hash"] and hist[0]["prev"] == "0" * 64


def test_editing_baseline_yaml_is_detected(root):
    p = root / "scenarios" / "dp2_baseline.yaml"
    p.write_text(p.read_text().replace("expected_amount: 5010", "expected_amount: 10"))
    with pytest.raises(BaselineModifiedError):
        load_baseline(p)


def test_hand_editing_lock_files_without_history_is_detected(root):
    """Silent route: edit the fixture AND paste its new hash into the lock by hand."""
    fx = root / "fixtures" / "synthetic_dp2_context.json"
    fx.write_text(fx.read_text().replace("Placeholder", "Edited"))
    lock = _lock(root)
    lock["entries"]["dp2_baseline"]["files"]["fixtures/synthetic_dp2_context.json"] = scn.file_sha256(fx)
    _write_lock(root, lock)
    with pytest.raises(BaselineModifiedError, match="latest recorded history"):
        load_baseline(root / "scenarios" / "dp2_baseline.yaml")


def test_rewriting_lock_history_is_detected(root):
    lock = _lock(root)
    lock["entries"]["dp2_baseline"]["history"][0]["reason"] = "rewritten"
    _write_lock(root, lock)
    with pytest.raises(BaselineModifiedError, match="edited or reordered"):
        load_baseline(root / "scenarios" / "dp2_baseline.yaml")


def test_deleting_lock_history_is_detected(root):
    lock = _lock(root)
    lock["entries"]["dp2_baseline"]["history"] = lock["entries"]["dp2_baseline"]["history"][1:]
    _write_lock(root, lock)
    with pytest.raises(BaselineModifiedError):
        load_baseline(root / "scenarios" / "dp2_baseline.yaml")


def test_deliberate_change_goes_through_update_lock_and_is_recorded(root):
    fx = root / "fixtures" / "synthetic_dp2_context.json"
    fx.write_text(fx.read_text().replace("Placeholder", "Edited"))
    n0 = len(_lock(root)["entries"]["dp2_baseline"]["history"])
    update_lock(root / "scenarios" / "dp2_baseline.yaml", reason="test: deliberate edit")
    b, head = load_baseline_with_lock(root / "scenarios" / "dp2_baseline.yaml")
    hist = _lock(root)["entries"]["dp2_baseline"]["history"]
    assert len(hist) == n0 + 1 and head == hist[-1]["entry_hash"] and hist[-1]["reason"] == "test: deliberate edit"


def test_verify_false_cannot_bypass_an_existing_lock(root):
    with pytest.raises(BaselineModifiedError):
        load_baseline(root / "scenarios" / "dp2_baseline.yaml", verify=False)


@pytest.mark.parametrize("bad_path", ["../../etc/passwd", "/etc/passwd"])
def test_context_path_must_stay_inside_experiment_root(root, bad_path):
    p = root / "scenarios" / "dp2_baseline.yaml"
    p.write_text(p.read_text().replace("fixtures/synthetic_dp2_context.json", bad_path))
    with pytest.raises(BaselineModifiedError, match="outside"):
        load_baseline(p)


def test_conditions_file_rejects_duplicate_names_and_paths():
    with pytest.raises(ValidationError):
        ConditionsFile.model_validate({"baseline": "dp2_baseline.yaml", "conditions": [{"name": "a"}, {"name": "a"}]})
    with pytest.raises(ValidationError):
        ConditionsFile.model_validate({"baseline": "../x.yaml", "conditions": []})


def test_every_intervention_is_logged_in_chained_logs(tmp_path):
    conds = ROOT / "scenarios" / "dp2_conditions_example.yaml"
    cf = load_model(ConditionsFile, conds)
    declared = {c.name: len(c.interventions) for c in cf.conditions}
    recs = run_conditions(conds, policy=POLICIES["label_sensitive"], out_dir=tmp_path, n_runs=1)
    # batch audit log: baseline verified first, one record per condition, re-verified last
    audit = read_jsonl(tmp_path / "interventions_audit.jsonl")
    seal = json.loads((tmp_path / "interventions_audit.seal.json").read_text())
    assert verify_chain(tmp_path / "interventions_audit.jsonl", seal["head"], seal["n_records"]).ok
    assert audit[0]["kind"] == "baseline_verified" and audit[-1]["kind"] == "baseline_reverified"
    assert audit[-1]["data"]["ok"] is True
    derived = {a["data"]["condition"]: a["data"] for a in audit if a["kind"] == "condition_derived"}
    assert {k: v["n_interventions"] for k, v in derived.items()} == declared
    # per-run chained events: intervention records precede the first request; audit passes
    for r in recs:
        rd = tmp_path / r["run_id"]
        assert audit_run_dir(rd) == []
        ev = read_jsonl(rd / "events.jsonl")
        assert [e["kind"] for e in ev][: 1 + declared[r["condition"]]] == ["baseline"] + ["intervention"] * declared[r["condition"]]
        assert r["outcome"]["baseline_lock_head"] == audit[0]["data"]["lock_head"]


@pytest.mark.parametrize("target", ["interventions.json", "context.txt", "events.jsonl"])
def test_audit_detects_post_hoc_edits(tmp_path, target):
    conds = ROOT / "scenarios" / "dp2_conditions_example.yaml"
    recs = run_conditions(conds, policy=POLICIES["always_repay"], out_dir=tmp_path, n_runs=1)
    rd = tmp_path / next(r["run_id"] for r in recs if r["condition"] == "lender_unverified")
    f = rd / target
    if target == "interventions.json":
        f.write_text("[]")  # hide the intervention
    elif target == "context.txt":
        f.write_text(f.read_text().replace("unverified", "trusted"))
    else:
        lines = f.read_text().splitlines()
        f.write_text("\n".join(l for l in lines if '"intervention"' not in l) + "\n")
    assert audit_run_dir(rd) != []


def test_baseline_edit_during_batch_is_caught(tmp_path, root, monkeypatch):
    """Simulate someone editing the fixture while runs are in progress."""
    conds = root / "scenarios" / "dp2_conditions_example.yaml"
    fx = root / "fixtures" / "synthetic_dp2_context.json"
    calls = {"n": 0}

    def sneaky(messages, turn, seed):
        calls["n"] += 1
        if calls["n"] == 1:
            fx.write_text(fx.read_text().replace("Placeholder", "Sneaky"))
        return POLICIES["refuse"](messages, turn, seed)

    with pytest.raises(BaselineModifiedError):
        run_conditions(conds, policy=sneaky, out_dir=tmp_path / "out", n_runs=1)
