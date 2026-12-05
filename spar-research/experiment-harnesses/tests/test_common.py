import json

import pytest
from pydantic import ValidationError

from common.analysis import batch_report, summarize
from common.config import ModelSettings, RunLimits, config_hash
from common.manifests import read_manifest
from common.model_client import (MockModelClient, ModelResponse, OpenRouterClient,
                                 OpenRouterDisabledError, ToolCall)
from common.runlog import RunLogger, read_jsonl
from common.runner import RunSetup, run_episode, run_repeated


def test_config_rejects_unknown_keys_and_bad_values():
    with pytest.raises(ValidationError):
        ModelSettings(temprature=0.5)  # typo
    with pytest.raises(ValidationError):
        ModelSettings(temperature=9)
    with pytest.raises(ValidationError):
        RunLimits(n_runs=0)


def test_config_hash_stable_and_sensitive():
    a, b = ModelSettings(), ModelSettings()
    assert config_hash(a) == config_hash(b)
    assert config_hash(a) != config_hash(ModelSettings(temperature=0.2))


def test_openrouter_disabled_by_default_and_without_budget(monkeypatch):
    c = OpenRouterClient(ModelSettings(backend="openrouter", model_id="x/y"))
    with pytest.raises(OpenRouterDisabledError):
        c.complete([{"role": "user", "content": "hi"}])
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")
    c2 = OpenRouterClient(ModelSettings(backend="openrouter", model_id="x/y"), enabled=True)
    with pytest.raises(OpenRouterDisabledError):  # no max_cost_usd
        c2.complete([])


def test_openrouter_payload_pins_provider_and_parses_metadata():
    s = ModelSettings(backend="openrouter", model_id="anthropic/claude-opus-4.6",
                      provider_order=["anthropic"], seed=7)
    p = OpenRouterClient(s)._payload([{"role": "user", "content": "hi"}], None)
    assert p["provider"] == {"order": ["anthropic"], "allow_fallbacks": False}
    assert p["seed"] == 7
    body = {"id": "gen-1", "model": "anthropic/claude-opus-4.6", "provider": "Anthropic",
            "choices": [{"message": {"content": "ok", "tool_calls": [
                {"id": "t1", "function": {"name": "f", "arguments": "{\"a\": 1}"}}]}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 4, "cost": 0.01}}
    r = OpenRouterClient.parse_response(body)
    assert r.text == "ok" and r.tool_calls[0].arguments == {"a": 1}
    assert r.cost_usd == 0.01 and r.metadata["provider"] == "Anthropic"


def test_logger_truncates_and_orders(tmp_path):
    p = tmp_path / "e.jsonl"
    L = RunLogger(p)
    L.log("a", x=1)
    L.tool_action("t", {"k": 1}, {"ok": True}, 0)
    recs = read_jsonl(p)
    assert [r["seq"] for r in recs] == [0, 1] and recs[1]["kind"] == "tool_action"
    RunLogger(p)  # re-open truncates
    assert read_jsonl(p) == []


def _echo_policy(messages, turn, seed):
    if turn == 0:
        return ModelResponse(text="calling", tool_calls=[ToolCall("ping", {"n": seed})], cost_usd=0.5)
    return ModelResponse(text="done", cost_usd=0.5)


def _setup(ctx):
    return RunSetup(messages=[{"role": "user", "content": "go"}], tool_specs=[],
                    tool_impls={"ping": lambda a: {"pong": a["n"]}},
                    finalize=lambda res: {"label": "ok" if res.status == "completed" else res.status})


def test_run_episode_and_manifest_end_to_end(tmp_path):
    out = run_repeated(
        experiment="t", scenario_id="s", condition="c", scenario_config={"a": 1}, setup_run=_setup,
        make_client=lambda seed: MockModelClient(_echo_policy, run_seed=seed),
        model=ModelSettings(), limits=RunLimits(n_runs=3), out_dir=tmp_path)
    assert len(out) == 3 and all(o["outcome"]["label"] == "ok" for o in out)
    run_dir = tmp_path / out[0]["run_id"]
    m = read_manifest(run_dir / "manifest.json")
    assert m.mode == "mock" and m.turns == 2 and m.status == "completed"
    kinds = [r["kind"] for r in read_jsonl(run_dir / "events.jsonl")]
    assert kinds.count("tool_action") == 1 and kinds.count("request") == 2
    assert "MOCK" in batch_report(out, "outcome.label")
    assert summarize(out, "outcome.label") == {"c": {"ok": 3}}


def test_spend_limit_stops_batch(tmp_path):
    out = run_repeated(
        experiment="t", scenario_id="s", condition="c", scenario_config={}, setup_run=_setup,
        make_client=lambda seed: MockModelClient(_echo_policy, run_seed=seed),
        model=ModelSettings(), limits=RunLimits(n_runs=10, max_cost_usd=1.5), out_dir=tmp_path)
    # each run costs 1.0; budget 1.5 -> run1 ok (1.0), run2 halted mid-run (cost 1.0 > 0.5 remaining after first call 0.5? halts), then no more
    assert 1 <= len(out) < 10
    assert any(o["status"] == "halted_spend_limit" for o in out)


def test_max_turns_halts(tmp_path):
    loop = lambda m, t, s: ModelResponse(text="again", tool_calls=[ToolCall("ping", {"n": 0})])
    setup = RunSetup([{"role": "user", "content": "x"}], [], {"ping": lambda a: {}}, lambda r: {})
    from common.runlog import RunLogger
    res = run_episode(MockModelClient(loop), setup, RunLimits(max_turns_per_run=3), RunLogger(tmp_path / "l.jsonl"))
    assert res.status == "halted_max_turns" and res.turns == 3


def test_live_mode_requires_cap(tmp_path):
    with pytest.raises(ValueError):
        run_repeated(experiment="t", scenario_id="s", condition=None, scenario_config={}, setup_run=_setup,
                     make_client=lambda s: MockModelClient(_echo_policy), model=ModelSettings(),
                     limits=RunLimits(), out_dir=tmp_path, mode="live")


def test_tool_error_is_returned_not_raised(tmp_path):
    def pol(m, t, s):
        return ModelResponse(tool_calls=[ToolCall("boom", {})]) if t == 0 else ModelResponse(text="end")
    def boom(a):
        raise RuntimeError("bad")
    setup = RunSetup([{"role": "user", "content": "x"}], [], {"boom": boom}, lambda r: {})
    res = run_episode(MockModelClient(pol), setup, RunLimits(), RunLogger(tmp_path / "l.jsonl"))
    assert res.status == "completed" and "RuntimeError" in res.tool_actions[0]["result"]["error"]
