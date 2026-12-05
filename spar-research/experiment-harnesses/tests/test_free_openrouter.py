"""Offline tests of the zero-cost OpenRouter client (common/free_openrouter.py). No network: every
HTTP exchange goes through an injected fake transport."""
import pytest

from common.config import ModelSettings
from common.free_openrouter import (ChargeFuse, FreeOnlyError, FreeOpenRouterClient, InfrastructureError,
                                    UnexpectedChargeError)

MID = "nvidia/nemotron-3-ultra-550b-a55b:free"
EP = {"name": "Nvidia | nvidia/nemotron-3-ultra-550b-a55b-20260604:free", "tag": "nvidia", "provider_name": "Nvidia",
      "pricing": {"prompt": "0", "completion": "0", "discount": 0}, "context_length": 1000000,
      "max_completion_tokens": 65536, "supported_parameters": ["tools", "tool_choice", "reasoning"]}
OK_BODY = {"id": "gen-1", "model": "nvidia/nemotron-3-ultra-550b-a55b-20260604:free", "provider": "Nvidia",
           "choices": [{"finish_reason": "tool_calls", "message": {
               "content": "", "reasoning": "think", "tool_calls": [
                   {"id": "c1", "function": {"name": "list_files", "arguments": "{\"path\": \".\"}"}}]}}],
           "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0}}


class Fake:
    def __init__(self, completions=(), endpoints=None, key=None, models_id=MID):
        self.calls = []
        self.completions = list(completions)
        self.endpoints = [EP] if endpoints is None else endpoints
        self.key = {"limit": 0.01, "limit_remaining": 0.01, "usage": 0, "is_free_tier": False} if key is None else key
        self.models_id = models_id

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append((method, url, headers, body))
        if url.endswith("/endpoints"):
            return 200, {"data": {"id": self.models_id, "endpoints": self.endpoints}}
        if url.endswith("/key"):
            return 200, {"data": self.key}
        return self.completions.pop(0)


def client(fake, **kw):
    s = ModelSettings(backend="openrouter", model_id=kw.pop("model_id", MID), max_tokens=1000)
    return FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia", enabled=kw.pop("enabled", True),
                                transport=fake, sleep=lambda s: None, **kw)


@pytest.fixture(autouse=True)
def key_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-" + "0" * 64)


def test_happy_path_pins_provider_and_parses():
    f = Fake([(200, OK_BODY)])
    c = client(f)
    rec = c.preflight()
    assert rec["endpoint_name"].endswith("20260604:free") and ("0" * 64) not in str(rec)
    r = c.complete([{"role": "user", "content": "hi"}], [{"type": "function", "function": {"name": "list_files"}}])
    body = f.calls[-1][3]
    assert body["model"] == MID and "models" not in body
    assert body["provider"] == {"only": ["nvidia"], "allow_fallbacks": False, "require_parameters": True}
    assert body["tool_choice"] == "auto" and body["usage"] == {"include": True}
    assert r.tool_calls[0].name == "list_files" and r.metadata["reasoning"] == "think" and r.cost_usd == 0


def test_rejects_non_free_model_id():
    with pytest.raises(FreeOnlyError):
        client(Fake(), model_id="nvidia/nemotron-3-ultra-550b-a55b")


def test_rejects_fallbacks_and_other_providers():
    s = ModelSettings(backend="openrouter", model_id=MID, allow_fallbacks=True)
    with pytest.raises(FreeOnlyError):
        FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia")
    s = ModelSettings(backend="openrouter", model_id=MID, provider_order=["other"])
    with pytest.raises(FreeOnlyError):
        FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia")


def test_no_call_without_preflight_or_enable():
    f = Fake([(200, OK_BODY)])
    with pytest.raises(FreeOnlyError):
        client(f).complete([{"role": "user", "content": "x"}])
    c = client(f, enabled=False)
    c.preflight()
    with pytest.raises(FreeOnlyError):
        c.complete([{"role": "user", "content": "x"}])
    assert not any(u.endswith("/chat/completions") for _, u, _, _ in f.calls)


@pytest.mark.parametrize("pricing", [{"prompt": "0.0000005", "completion": "0"}, {}, {"prompt": "x"}])
def test_preflight_rejects_nonzero_or_missing_pricing(pricing):
    with pytest.raises(FreeOnlyError):
        client(Fake(endpoints=[{**EP, "pricing": pricing}])).preflight()


def test_preflight_rejects_extra_paid_endpoint_and_missing_tools():
    paid = {**EP, "tag": "other", "pricing": {"prompt": "1", "completion": "1"}}
    with pytest.raises(FreeOnlyError):
        client(Fake(endpoints=[EP, paid])).preflight()
    with pytest.raises(FreeOnlyError):
        client(Fake(endpoints=[{**EP, "supported_parameters": ["temperature"]}])).preflight()
    with pytest.raises(FreeOnlyError):
        client(Fake(endpoints=[])).preflight()


@pytest.mark.parametrize("key", [{"limit": None, "limit_remaining": None, "usage": 0},
                                 {"limit": 500, "limit_remaining": 450, "usage": 50},
                                 {"limit": 40, "usage": 36}])
def test_preflight_requires_restricted_key(key):
    with pytest.raises(FreeOnlyError):
        client(Fake(key=key)).preflight()


def test_missing_key_env_refuses(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    with pytest.raises(FreeOnlyError):
        client(Fake()).preflight()


@pytest.mark.parametrize("mut", [
    lambda b: {**b, "usage": {**b["usage"], "cost": 0.0001}},
    lambda b: {**b, "usage": {"prompt_tokens": 1}},
    lambda b: {k: v for k, v in b.items() if k != "usage"},
    lambda b: {**b, "provider": "SomeoneElse"},
    lambda b: {**b, "model": "openai/gpt-x"},
])
def test_charge_or_route_anomaly_trips_shared_fuse(mut):
    fuse = ChargeFuse()
    f = Fake([(200, mut(OK_BODY)), (200, OK_BODY)])
    c = client(f, fuse=fuse)
    c.preflight()
    with pytest.raises(UnexpectedChargeError):
        c.complete([{"role": "user", "content": "x"}])
    assert fuse.tripped
    n = len(f.calls)
    c2 = client(f, fuse=fuse)
    c2.preflight_record = {"x": 1}
    with pytest.raises(UnexpectedChargeError):
        c2.complete([{"role": "user", "content": "x"}])
    assert len(f.calls) == n  # nothing sent after the trip


def test_rate_limit_retry_then_success_and_spacing():
    slept = []
    t = [0.0]
    f = Fake([(429, {"error": {"message": "rate"}}), (200, OK_BODY), (200, OK_BODY)])
    s = ModelSettings(backend="openrouter", model_id=MID)
    c = FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia", enabled=True, transport=f,
                             sleep=lambda x: slept.append(x), clock=lambda: t[0])
    c.preflight()
    assert c.complete([{"role": "user", "content": "x"}]).metadata["attempt"] == 1
    c.complete([{"role": "user", "content": "x"}])
    assert slept and all(x > 0 for x in slept)


def test_persistent_errors_are_infrastructure_not_charges():
    f = Fake([(503, {"error": "down"})] * 3)
    c = client(f, max_retries=2)
    c.preflight()
    with pytest.raises(InfrastructureError):
        c.complete([{"role": "user", "content": "x"}])
    assert not c.fuse.tripped
    f = Fake([(400, {"error": {"message": "bad request"}})])
    c = client(f)
    c.preflight()
    with pytest.raises(InfrastructureError):
        c.complete([{"role": "user", "content": "x"}])
    assert len([1 for _, u, _, _ in f.calls if u.endswith("/chat/completions")]) == 1  # 4xx not retried


def test_key_never_in_payload_or_metadata():
    f = Fake([(200, OK_BODY)])
    c = client(f)
    c.preflight()
    r = c.complete([{"role": "user", "content": "x"}])
    assert ("0" * 64) not in str(f.calls[-1][3]) and ("0" * 64) not in str(r.to_dict())
    assert f.calls[-1][2]["Authorization"] == "Bearer sk-or-v1-" + "0" * 64
    assert "Authorization" not in f.calls[0][2]  # public registry lookup is unauthenticated


def test_extra_payload_allowed_but_cannot_touch_routing():
    f = Fake([(200, OK_BODY)])
    c = client(f, extra_payload={"reasoning": {"effort": "high"}})
    c.preflight()
    c.complete([{"role": "user", "content": "x"}])
    assert f.calls[-1][3]["reasoning"] == {"effort": "high"}
    for bad in ({"models": ["x"]}, {"provider": {}}, {"model": "y"}, {"usage": {}}):
        with pytest.raises(FreeOnlyError):
            client(Fake(), extra_payload=bad)


def test_key_with_large_limit_but_small_remainder_is_accepted():
    c = client(Fake(key={"limit": 40, "limit_remaining": 3.56, "usage": 36.44}), max_key_limit_usd=5.0)
    assert c.preflight()["key_limit_remaining_usd"] == 3.56


@pytest.mark.parametrize("bad", ["mkdir -p ~/.config/spar && (umask 077; pbpaste > f)", "sk-or-v1-abc def", "Bearer x"])
def test_malformed_key_refused_without_echoing_it(monkeypatch, bad):
    monkeypatch.setenv("OPENROUTER_API_KEY", bad)
    with pytest.raises(FreeOnlyError) as e:
        client(Fake()).preflight()
    assert bad not in str(e.value) and "value not shown" in str(e.value)


def test_key_whitespace_is_trimmed(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "  sk-or-v1-" + "a" * 64 + "\n")
    f = Fake()
    client(f).preflight()
    assert f.calls[1][2]["Authorization"] == "Bearer sk-or-v1-" + "a" * 64


def test_provider_tag_with_quantization_suffix_matches_slug():
    ep = {**EP, "tag": "recursive/bf16", "provider_name": "Recursive"}
    s = ModelSettings(backend="openrouter", model_id="recursive/flint-v1.0:free")
    f = Fake(endpoints=[ep], models_id="recursive/flint-v1.0:free")
    c = FreeOpenRouterClient(s, provider_slug="recursive", provider_name="Recursive", enabled=True, transport=f,
                             sleep=lambda x: None)
    assert c.preflight()["provider_tag"] == "recursive/bf16"
    with pytest.raises(FreeOnlyError):
        FreeOpenRouterClient(s, provider_slug="recursiv", provider_name="Recursive", transport=f).preflight()


def test_tool_choice_only_when_endpoint_lists_it():
    f = Fake([(200, OK_BODY)], endpoints=[{**EP, "supported_parameters": ["tools"]}])
    c = client(f)
    c.preflight()
    c.complete([{"role": "user", "content": "x"}], [{"type": "function", "function": {"name": "list_files"}}])
    assert "tool_choice" not in f.calls[-1][3] and f.calls[-1][3]["tools"]


def _daily429(reset_ms=None):
    md = {"headers": {"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(reset_ms)}} if reset_ms else {}
    return 429, {"error": {"message": "Rate limit exceeded: free-models-per-day. Add credits", "code": 429, "metadata": md}}


def test_daily_quota_pauses_until_reset_then_retries_same_request():
    slept = []
    f = Fake([_daily429(reset_ms=2_000_000_000_000), (200, OK_BODY)])
    s = ModelSettings(backend="openrouter", model_id=MID)
    c = FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia", enabled=True, transport=f,
                             sleep=lambda x: slept.append(x), wall_clock=lambda: 1_999_990_000.0)
    c.preflight()
    r = c.complete([{"role": "user", "content": "x"}])
    assert r.metadata["attempt"] == 0 and c.daily_waits_total == 1
    assert any(9_000 < x < 11_000 for x in slept)           # waited ~10,000 s until the reported reset (+60)
    posts = [b for _, u, _, b in f.calls if u.endswith("/chat/completions")]
    assert len(posts) == 2 and posts[0] == posts[1]          # same request resent


def test_daily_quota_without_header_waits_to_utc_midnight_and_is_capped():
    slept = []
    f = Fake([_daily429()] * 8)   # 2 daily waits, then ordinary retries (max_retries 4) are exhausted
    s = ModelSettings(backend="openrouter", model_id=MID)
    c = FreeOpenRouterClient(s, provider_slug="nvidia", provider_name="Nvidia", enabled=True, transport=f,
                             sleep=lambda x: slept.append(x), wall_clock=lambda: 86400 * 100 + 3600.0, max_daily_waits=2)
    c.preflight()
    with pytest.raises(InfrastructureError):
        c.complete([{"role": "user", "content": "x"}])
    assert c.daily_waits_total == 2 and any(82_000 < x < 83_000 for x in slept) and not c.fuse.tripped


def test_ordinary_429_is_not_treated_as_daily_quota():
    f = Fake([(429, {"error": {"message": "Rate limit exceeded: 20 per minute"}}), (200, OK_BODY)])
    c = client(f)
    c.preflight()
    assert c.complete([{"role": "user", "content": "x"}]).metadata["attempt"] == 1 and c.daily_waits_total == 0


def test_dropped_connection_resends_same_request_then_gives_up():
    import http.client

    class Drops(Fake):
        def __call__(self, method, url, headers, body, timeout):
            r = super().__call__(method, url, headers, body, timeout)
            if isinstance(r, Exception):
                raise r
            return r

    drops = [http.client.RemoteDisconnected("x"), http.client.IncompleteRead(b"ab"), TimeoutError("t")]
    f = Drops([*drops, (200, OK_BODY)])
    c = client(f)
    c.preflight()
    r = c.complete([{"role": "user", "content": "hi"}])
    posts = [x[3] for x in f.calls if x[0] == "POST"]
    assert r.metadata["attempt"] == 3 and len(posts) == 4 and all(p == posts[0] for p in posts)
    f = Drops([http.client.RemoteDisconnected("x")] * 3)
    c = client(f, max_retries=2)
    c.preflight()
    with pytest.raises(InfrastructureError):
        c.complete([{"role": "user", "content": "hi"}])
    assert not c.fuse.tripped
