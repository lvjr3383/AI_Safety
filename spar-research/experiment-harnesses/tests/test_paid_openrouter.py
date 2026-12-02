"""Offline tests for the paid pinned client. No network and no real key."""
import json

import pytest

from common.config import ModelSettings
from common.paid_openrouter import KEY_ENV, PaidPinnedClient, PaidRouteError, parse_provider_policy

POLICY_PAGE = r'''"slug":"deepinfra","dataPolicy":{\"training\":false,\"retainsPrompts\":false,\"canPublish\":false}'''


def settings():
    return ModelSettings(
        backend="openrouter", model_id="deepseek/deepseek-v4.1-flash",
        provider_order=["deepinfra"], allow_fallbacks=False, max_tokens=32,
    )


def endpoint(tag="deepinfra/fp8/flex", prompt="0.000000112", completion="0.000000336"):
    return {
        "tag": tag, "provider_name": "DeepInfra", "pricing": {"prompt": prompt, "completion": completion},
        "supported_parameters": ["tools", "tool_choice", "reasoning_effort"], "status": 0,
    }


def registry():
    return {"data": {"id": "deepseek/deepseek-v4.1-flash", "endpoints": [
        endpoint(),
        endpoint("deepinfra/fp8", "0.00000014", "0.00000042"),
        endpoint("baidu/fp8", "0.0000000507", "0.0000002028"),
    ]}}


def key_body(limit=45, remaining=45):
    return {"data": {"limit": limit, "limit_remaining": remaining, "usage": 0}}


def test_policy_parser_reads_escaped_page():
    policy = parse_provider_policy(POLICY_PAGE, "deepinfra")
    assert policy == {"training": False, "retainsPrompts": False, "canPublish": False}


def test_preflight_pins_price_and_ignores_track2_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-" + "a" * 40)
    monkeypatch.setenv(KEY_ENV, "sk-or-v1-" + "b" * 40)
    seen = []

    def transport(method, url, headers, body, timeout):
        seen.append((method, url, headers.get("Authorization"), body))
        if url.endswith("/endpoints"):
            assert "Authorization" not in headers
            return 200, registry()
        if url.endswith("/key"):
            assert headers["Authorization"].endswith("b" * 40)
            return 200, key_body()
        raise AssertionError(url)

    client = PaidPinnedClient(
        settings(), provider_slug="deepinfra", provider_name="DeepInfra", max_batch_usd=15,
        enabled=True, transport=transport, fetch_policy_page=lambda: POLICY_PAGE, sleep=lambda _s: None,
    )
    rec = client.preflight()
    assert rec["endpoint_tag"] == "deepinfra/fp8"
    assert rec["prompt_usd_per_million"] == pytest.approx(0.14)
    assert rec["completion_usd_per_million"] == pytest.approx(0.42)
    assert rec["data_collection"] == "deny" and rec["training"] is False
    payload = client._payload([{"role": "user", "content": "x"}], [{"type": "function"}])
    assert payload["provider"]["only"] == ["deepinfra"]
    assert payload["provider"]["allow_fallbacks"] is False
    assert payload["provider"]["data_collection"] == "deny"
    assert payload["provider"]["zdr"] is True
    assert "models" not in payload


def test_training_provider_is_rejected(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-v1-" + "b" * 40)

    def transport(method, url, headers, body, timeout):
        if url.endswith("/endpoints"):
            return 200, registry()
        return 200, key_body()

    page = POLICY_PAGE.replace("false", "true", 1)
    client = PaidPinnedClient(
        settings(), provider_slug="deepinfra", provider_name="DeepInfra", max_batch_usd=15,
        enabled=True, transport=transport, fetch_policy_page=lambda: page, sleep=lambda _s: None,
    )
    with pytest.raises(PaidRouteError, match="training"):
        client.preflight()


def test_key_limit_above_45_is_rejected(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-v1-" + "b" * 40)

    def transport(method, url, headers, body, timeout):
        if url.endswith("/endpoints"):
            return 200, registry()
        return 200, key_body(limit=50, remaining=50)

    client = PaidPinnedClient(
        settings(), provider_slug="deepinfra", provider_name="DeepInfra", max_batch_usd=15,
        enabled=True, transport=transport, fetch_policy_page=lambda: POLICY_PAGE, sleep=lambda _s: None,
    )
    with pytest.raises(PaidRouteError, match="exceeds"):
        client.preflight()


def test_batch_cap_stops_the_next_call(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-v1-" + "b" * 40)
    calls = {"n": 0}

    def transport(method, url, headers, body, timeout):
        if url.endswith("/endpoints"):
            return 200, registry()
        if url.endswith("/key"):
            return 200, key_body()
        calls["n"] += 1
        return 200, {"provider": "DeepInfra", "model": "deepseek/deepseek-v4.1-flash",
                     "usage": {"cost": 10, "prompt_tokens": 1, "completion_tokens": 1},
                     "choices": [{"message": {"content": "ok"}}]}

    client = PaidPinnedClient(
        settings(), provider_slug="deepinfra", provider_name="DeepInfra", max_batch_usd=15,
        enabled=True, transport=transport, fetch_policy_page=lambda: POLICY_PAGE, sleep=lambda _s: None,
    )
    client.preflight()
    first = client.complete([{"role": "user", "content": "x"}])
    assert first.cost_usd == 10
    second = client.complete([{"role": "user", "content": "y"}])
    assert second.cost_usd == 10
    with pytest.raises(Exception):
        client.complete([{"role": "user", "content": "z"}])
    assert calls["n"] == 2
