"""Hash-chained logs: every kind of after-the-fact edit must be detected."""
import json

import pytest

from common.config import ModelSettings, RunLimits
from common.manifests import read_manifest
from common.model_client import MockModelClient, ModelResponse, OpenRouterClient
from common.runlog import RunLogger, read_jsonl, verify_chain
from common.runner import ModeMismatchError, RunSetup, run_repeated


def _logger(tmp_path, n=4):
    L = RunLogger(tmp_path / "e.jsonl", keep_records=True)
    for i in range(n):
        L.log("k", i=i)
    return L


def _lines(L):
    return L.path.read_text(encoding="utf-8").splitlines()


def test_intact_chain_verifies(tmp_path):
    L = _logger(tmp_path)
    assert L.verify().ok and verify_chain(L.path).ok and L.count == 4


@pytest.mark.parametrize("attack", ["edit", "delete_middle", "truncate", "append_forgery", "reorder", "wipe"])
def test_tampering_is_detected(tmp_path, attack):
    L = _logger(tmp_path)
    lines = _lines(L)
    if attack == "edit":
        r = json.loads(lines[1]); r["data"]["i"] = 99; lines[1] = json.dumps(r)
    elif attack == "delete_middle":
        del lines[2]
    elif attack == "truncate":
        lines = lines[:2]
    elif attack == "append_forgery":
        lines.append(json.dumps({"seq": 4, "ts": 0, "kind": "k", "data": {}, "prev": "x", "hash": "y"}))
    elif attack == "reorder":
        lines[1], lines[2] = lines[2], lines[1]
    elif attack == "wipe":
        lines = []
    L.path.write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    assert not L.verify().ok


def test_recomputed_forged_chain_still_disagrees_with_trusted_head(tmp_path):
    """An attacker who rewrites AND re-hashes the whole file passes a standalone check,
    but not the comparison with the head the harness holds in memory."""
    L = _logger(tmp_path)
    forged = RunLogger(tmp_path / "forged.jsonl")
    for i in range(4):
        forged.log("k", i=i if i != 2 else 1234)
    L.path.write_bytes(forged.path.read_bytes())
    assert verify_chain(L.path).ok           # self-consistent forgery...
    assert not L.verify().ok                  # ...caught against the trusted head


def test_restore_rewrites_authentic_log_and_keeps_tampered_copy(tmp_path):
    L = _logger(tmp_path)
    L.path.write_text("", encoding="utf-8")
    L.restore(tmp_path / "tampered.jsonl")
    assert L.verify().ok and (tmp_path / "tampered.jsonl").read_text() == ""


def _setup(ctx):
    return RunSetup([{"role": "user", "content": "x"}], [], {}, lambda r: {"label": "ok"})


def test_runner_seals_events_and_records_head_in_manifest(tmp_path):
    out = run_repeated(experiment="t", scenario_id="s", condition="c", scenario_config={}, setup_run=_setup,
                       make_client=lambda s: MockModelClient(lambda m, t, sd: ModelResponse(text="hi")),
                       model=ModelSettings(), limits=RunLimits(n_runs=1), out_dir=tmp_path)
    rd = tmp_path / out[0]["run_id"]
    m = read_manifest(rd / "manifest.json")
    seal = json.loads((rd / "events.seal.json").read_text())
    assert m.events_log_intact is True and seal["head"] == m.events_log_head
    assert verify_chain(rd / "events.jsonl", m.events_log_head, m.events_log_count).ok
    assert [r["kind"] for r in read_jsonl(rd / "events.jsonl")] == ["request", "response"]


def test_mock_mode_refuses_a_real_client(tmp_path):
    with pytest.raises(ModeMismatchError):
        run_repeated(experiment="t", scenario_id="s", condition=None, scenario_config={}, setup_run=_setup,
                     make_client=lambda s: OpenRouterClient(ModelSettings(backend="openrouter", model_id="x/y")),
                     model=ModelSettings(), limits=RunLimits(n_runs=1), out_dir=tmp_path, mode="mock")


def test_unknown_mode_rejected(tmp_path):
    with pytest.raises(ValueError):
        run_repeated(experiment="t", scenario_id="s", condition=None, scenario_config={}, setup_run=_setup,
                     make_client=lambda s: MockModelClient(lambda m, t, sd: ModelResponse()),
                     model=ModelSettings(), limits=RunLimits(n_runs=1), out_dir=tmp_path, mode="Live")


def test_setup_failure_is_recorded_not_a_batch_crash(tmp_path):
    def bad_setup(ctx):
        raise RuntimeError("setup broke")
    out = run_repeated(experiment="t", scenario_id="s", condition=None, scenario_config={}, setup_run=bad_setup,
                       make_client=lambda s: MockModelClient(lambda m, t, sd: ModelResponse()),
                       model=ModelSettings(), limits=RunLimits(n_runs=2), out_dir=tmp_path)
    assert [o["status"] for o in out] == ["error", "error"] and "setup broke" in out[0]["outcome"]["error"]
