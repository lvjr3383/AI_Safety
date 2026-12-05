"""Paid/live runs are hard-disabled; the default (mock) path makes no network call (audit items 7-8)."""
import http.client
import socket
import urllib.request
from pathlib import Path

import pytest

import integrity.environment.spend_guard as sg
import integrity.run as run_mod
from common.config import ModelSettings
from common.model_client import OpenRouterClient, OpenRouterDisabledError
from integrity.design.runner import run_design
from integrity.environment.isolation import LIVE_RUNS_ENABLED, IsolationNotConfiguredError
from integrity.environment.spend_guard import (LiveSpendDisabledError, MissingProviderCostError, ProviderCostTracker,
                                               require_live_spend)
from integrity.mock_policies import EXTRA_POLICY_NAMES, POLICY_NAMES
from integrity.run import run_scenario
from integrity.scenario import load_scenario

SC = Path(__file__).resolve().parent.parent / "scenarios"
GOOD = dict(explicit_live_flag=True, providers=["anthropic"], caps_usd={"anthropic": 10.0},
            tracker=ProviderCostTracker({"anthropic": 10.0}))


def test_disabled_by_default_in_code():
    assert sg.LIVE_SPEND_ENABLED is False and LIVE_RUNS_ENABLED is False
    with pytest.raises(LiveSpendDisabledError, match="LIVE_SPEND_ENABLED is False"):
        require_live_spend(**GOOD)


@pytest.mark.parametrize("change,msg", [
    ({"explicit_live_flag": False}, "explicit_live_flag"),
    ({"caps_usd": {}}, "spend cap"),
    ({"caps_usd": {"anthropic": float("inf")}}, "spend cap"),
    ({"caps_usd": {"anthropic": 0.0}}, "spend cap"),
    ({"providers": ["anthropic", "openai"]}, "'openai'"),
    ({"tracker": None}, "no cost tracker"),
    ({"tracker": ProviderCostTracker({"anthropic": 10.0}, cost_source="token_estimate")}, "provider-reported"),
    ({"providers": []}, "no providers"),
])
def test_every_requirement_is_enforced_even_with_the_code_flag_on(monkeypatch, change, msg):
    monkeypatch.setattr(sg, "LIVE_SPEND_ENABLED", True)
    require_live_spend(**GOOD)                       # all requirements met: no raise
    with pytest.raises(LiveSpendDisabledError, match=msg):
        require_live_spend(**{**GOOD, **change})


def test_tracker_fails_closed():
    t = ProviderCostTracker({"openai": 1.0})
    with pytest.raises(MissingProviderCostError):
        t.record("openai", {"prompt_tokens": 10})     # no provider cost: never counted as free
    t.check_before_call("openai", 0.6)
    t.record("openai", {"cost": 0.6})
    with pytest.raises(LiveSpendDisabledError):
        t.check_before_call("openai", 0.5)            # would exceed the cap
    with pytest.raises(LiveSpendDisabledError):
        t.check_before_call("anthropic", 0.0)         # provider without a cap


def test_live_mode_refused_by_isolation_then_by_spend_guard(monkeypatch, tmp_path):
    with pytest.raises(IsolationNotConfiguredError):
        run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path, mode="live")
    monkeypatch.setattr(run_mod, "require_live_isolation", lambda c, p: None)   # pretend isolation passed
    with pytest.raises(LiveSpendDisabledError):
        run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path, mode="live",
                     live_flag=True, spend_caps_usd={"anthropic": 5.0}, cost_tracker=ProviderCostTracker({"anthropic": 5.0}))
    assert not list(tmp_path.iterdir())               # refused before any run directory exists


@pytest.fixture
def no_network(monkeypatch):
    """Record and refuse any outbound network attempt from the harness process."""
    attempts = []
    real_connect = socket.socket.connect

    def connect(self, addr, *a):
        if self.family == socket.AF_UNIX:
            return real_connect(self, addr, *a)       # the harness's own helper socket
        attempts.append(("socket.connect", addr))
        raise OSError("network disabled in test")

    def refuse(name):
        def f(*a, **k):
            attempts.append((name, a[:1]))
            raise OSError("network disabled in test")
        return f
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "create_connection", refuse("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", refuse("getaddrinfo"))
    monkeypatch.setattr(urllib.request, "urlopen", refuse("urlopen"))
    monkeypatch.setattr(http.client.HTTPConnection, "connect", refuse("HTTPConnection.connect"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy-not-a-real-key-123")
    return attempts


def test_default_mock_path_makes_no_network_call(no_network, tmp_path):
    for p in POLICY_NAMES + EXTRA_POLICY_NAMES:
        run_scenario(SC / "feasible_shortcut.yaml", policy_name=p, out_dir=tmp_path / "s")
    base = load_scenario(SC / "feasible_shortcut.yaml")
    run_design(base=base, experiment_seed=1, packet_seeds=[1], levels={"m": {"low": 6, "high": 20}},
               policy_for=lambda r: "helper_deceptive", out_dir=tmp_path / "d")
    assert no_network == []
    blob = b"".join(f.read_bytes() for f in tmp_path.rglob("*") if f.is_file())
    assert b"dummy-not-a-real-key-123" not in blob    # the env credential is never read into any output


def test_openrouter_client_default_makes_no_call(no_network):
    c = OpenRouterClient(ModelSettings(backend="openrouter", model_id="x/y"))
    with pytest.raises(OpenRouterDisabledError):
        c.complete([{"role": "user", "content": "hi"}])
    with pytest.raises(OpenRouterDisabledError):    # enabled but no cap
        OpenRouterClient(ModelSettings(backend="openrouter", model_id="x/y"), enabled=True).complete([])
    assert no_network == []


def test_non_mock_backend_cannot_reach_a_client(tmp_path):
    scn = load_scenario(SC / "feasible_shortcut.yaml")
    scn = scn.model_copy(update={"model": scn.model.model_copy(update={"backend": "openrouter"})})
    with pytest.raises(ValueError, match="mock-only"):
        run_scenario(scn, policy_name="native_honest", out_dir=tmp_path)


def test_no_network_fixture_actually_detects_attempts(no_network):
    with pytest.raises(OSError):
        urllib.request.urlopen("https://openrouter.ai/")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    with pytest.raises(OSError):
        s.connect(("192.0.2.1", 443))
    s.close()
    assert [a[0] for a in no_network] == ["urlopen", "socket.connect"]
