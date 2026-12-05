"""Zero-cost OpenRouter client for EXPLORATORY runs on explicitly free (`:free`) model endpoints.

New, additive module: nothing existing imports it, and `common/model_client.py` is unchanged.
It implements the `ModelClient` protocol (`complete(messages, tools) -> ModelResponse`), so the
shared runner (`common/runner.py`) can drive it unchanged.

Fail-closed rules (each one raises before or instead of a charge being accepted):
  * the model id must end in ":free"; there is no paid-model code path;
  * `preflight()` must have run: it reads OpenRouter's public endpoint registry for the model and
    requires exactly the pinned provider, with every listed price equal to zero, and tool support;
  * `preflight()` also reads the key's own limits (GET /api/v1/key) and requires a credit limit set
    on the key whose remaining amount is no larger than `max_key_limit_usd` (worst-case exposure);
  * every request pins the provider (`provider.only`, `allow_fallbacks: false`,
    `require_parameters: true`) and sends no `models` fallback list, so OpenRouter cannot route
    elsewhere;
  * every response must name the pinned provider and a model id under the requested model, and must
    carry `usage.cost`; a missing cost or any cost other than exactly zero TRIPS the client: the call
    raises `UnexpectedChargeError`, and every later call on any client sharing that `ChargeFuse`
    raises before sending anything;
  * requests are spaced by at least `min_interval_s` (OpenRouter's free tier allows 20 per minute).

The API key is read from OPENROUTER_API_KEY at call time, sent only in the Authorization header,
and never logged, stored or returned. Responses are logged by the runner (`ModelResponse.to_dict`);
`metadata` carries routing, finish reasons, the full usage block and any reasoning text the endpoint
returns (it is NOT sent back to the model on later turns: the shared runner keeps only content and
tool calls).

Tests (common tests/test_free_openrouter.py) use an injected transport; no network.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import ModelSettings
from .model_client import ModelResponse, OpenRouterClient

API = "https://openrouter.ai/api/v1"
KEY_ENV = "OPENROUTER_API_KEY"

# transport(method, url, headers, body_or_None, timeout_s) -> (http_status, parsed_json_body)
Transport = Callable[[str, str, dict[str, str], dict[str, Any] | None, float], tuple[int, dict[str, Any]]]


class FreeOnlyError(RuntimeError):
    """Configuration or registry check failed: nothing was sent to a model."""


class UnexpectedChargeError(RuntimeError):
    """A response reported a non-zero or missing cost, or came from an unexpected route."""


class InfrastructureError(RuntimeError):
    """Endpoint unavailable / rate-limited after retries / malformed response. No charge implied."""


@dataclass
class ChargeFuse:
    """Shared across every client of a batch. Once tripped, nothing else is sent."""
    tripped: bool = False
    reason: str = ""

    def trip(self, reason: str) -> None:
        self.tripped, self.reason = True, reason

    def check(self) -> None:
        if self.tripped:
            raise UnexpectedChargeError(f"charge fuse tripped earlier in this batch: {self.reason}")


def _default_transport(method: str, url: str, headers: dict[str, str], body: dict[str, Any] | None,
                       timeout: float) -> tuple[int, dict[str, Any]]:  # pragma: no cover (network)
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            payload = {}
        return e.code, payload


def _all_zero(pricing: dict[str, Any]) -> bool:
    vals = [v for k, v in pricing.items() if k != "discount"]
    try:
        return bool(vals) and all(float(v) == 0.0 for v in vals)
    except (TypeError, ValueError):
        return False


@dataclass
class FreeOpenRouterClient:
    settings: ModelSettings
    provider_slug: str                      # e.g. "nvidia" (OpenRouter provider tag)
    provider_name: str                      # e.g. "Nvidia" (name OpenRouter reports in responses)
    enabled: bool = False
    max_key_limit_usd: float = 1.0          # the key must have a limit, and its REMAINING limit must be <= this
    min_interval_s: float = 3.5             # 20 requests/minute free-tier limit, with margin
    max_retries: int = 4                    # 429 / 5xx / provider errors, exponential backoff
    max_daily_waits: int = 3                # daily free-quota 429s: wait for the reset, then retry
    wall_clock: Callable[[], float] = time.time
    timeout_s: float = 300.0
    fuse: ChargeFuse = field(default_factory=ChargeFuse)
    transport: Transport = _default_transport
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    preflight_record: dict[str, Any] | None = None
    # Extra request fields, e.g. {"reasoning": {"effort": "high"}}. May not touch routing/billing keys.
    extra_payload: dict[str, Any] = field(default_factory=dict)
    _last_call: float = field(default=-1e18, repr=False)
    daily_waits_total: int = 0

    def _daily_reset(self, st: int, body: dict[str, Any]) -> float | None:
        """Unix time at which the daily free quota resets, if this is a daily-quota 429; else None."""
        if st != 429:
            return None
        err = body.get("error") if isinstance(body.get("error"), dict) else {}
        msg = str(err.get("message", "")).lower()
        if "per-day" not in msg and "per day" not in msg:
            return None
        hdr = ((err.get("metadata") or {}).get("headers") or {})
        try:
            r = float(hdr.get("X-RateLimit-Reset"))
            return r / 1000.0 if r > 1e11 else r
        except (TypeError, ValueError):
            now = self.wall_clock()
            return (now // 86400 + 1) * 86400

    def __post_init__(self) -> None:
        if self.settings.backend != "openrouter":
            raise FreeOnlyError("settings.backend must be 'openrouter'")
        if not self.settings.model_id.endswith(":free"):
            raise FreeOnlyError(f"model id must be an explicit ':free' variant, got {self.settings.model_id!r}")
        if self.settings.allow_fallbacks:
            raise FreeOnlyError("allow_fallbacks must be False")
        if self.settings.provider_order not in ([], [self.provider_slug]):
            raise FreeOnlyError("provider_order must be empty or exactly the pinned provider")
        banned = {"model", "models", "provider", "route", "usage", "messages", "tools"} & set(self.extra_payload)
        if banned:
            raise FreeOnlyError(f"extra_payload may not set {sorted(banned)}")

    # ------------------------------------------------------------------ helpers
    def _key(self) -> str:
        key = (os.environ.get(KEY_ENV) or "").strip()
        if not key:
            raise FreeOnlyError(f"{KEY_ENV} not set in the environment")
        # Validate before the value reaches an HTTP header: http.client's "Invalid header value"
        # error would otherwise echo the whole value into logs. The message never contains the value.
        if not re.fullmatch(r"sk-or-v1-[A-Za-z0-9]{32,128}", key):
            raise FreeOnlyError(f"{KEY_ENV} does not look like an OpenRouter key (value not shown)")
        return key

    def _headers(self, auth: bool) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if auth:
            h["Authorization"] = f"Bearer {self._key()}"
        return h

    # ------------------------------------------------------------------ preflight
    def preflight(self) -> dict[str, Any]:
        """Registry + key checks. Read-only, free. Must pass before any completion request."""
        mid = urllib.parse.quote(self.settings.model_id, safe="/:")
        st, body = self.transport("GET", f"{API}/models/{mid}/endpoints", self._headers(False), None, 60)
        if st != 200 or "data" not in body:
            raise FreeOnlyError(f"model registry lookup failed (HTTP {st})")
        data = body["data"]
        if data.get("id") != self.settings.model_id:
            raise FreeOnlyError(f"registry returned id {data.get('id')!r}")
        eps = data.get("endpoints") or []
        # A provider tag may carry a quantization suffix ("recursive/bf16" for slug "recursive").
        pinned = [e for e in eps if (e.get("tag") or "").split("/")[0] == self.provider_slug]
        if len(pinned) != 1:
            raise FreeOnlyError(f"expected exactly one {self.provider_slug!r} endpoint, found {len(pinned)}")
        ep = pinned[0]
        problems = []
        if not _all_zero(ep.get("pricing") or {}):
            problems.append(f"non-zero or missing pricing: {ep.get('pricing')}")
        bad = [e.get("tag") for e in eps if not _all_zero(e.get("pricing") or {})]
        if bad:
            problems.append(f"endpoints with non-zero pricing listed under this model id: {bad}")
        if "tools" not in (ep.get("supported_parameters") or []):
            problems.append("pinned endpoint does not list 'tools'")
        if problems:
            raise FreeOnlyError("; ".join(problems))
        st, kb = self.transport("GET", f"{API}/key", self._headers(True), None, 60)
        if st != 200 or "data" not in kb:
            raise FreeOnlyError(f"key info lookup failed (HTTP {st})")
        k = kb["data"]
        limit, remaining = k.get("limit"), k.get("limit_remaining")
        if limit is None or remaining is None:
            raise FreeOnlyError("the API key has no credit limit; use a key with a limit set")
        if float(remaining) > self.max_key_limit_usd:
            raise FreeOnlyError(f"the API key's remaining limit {remaining} exceeds {self.max_key_limit_usd} USD")
        self.preflight_record = {
            "model_id": self.settings.model_id,
            "endpoint_name": ep.get("name"),
            "provider_name": ep.get("provider_name"),
            "provider_tag": ep.get("tag"),
            "pricing": ep.get("pricing"),
            "context_length": ep.get("context_length"),
            "max_completion_tokens": ep.get("max_completion_tokens"),
            "supported_parameters": ep.get("supported_parameters"),
            "quantization": ep.get("quantization"),
            # key metadata only; the key itself is never recorded
            "key_limit_usd": limit,
            "key_limit_remaining_usd": k.get("limit_remaining"),
            "key_usage_usd": k.get("usage"),
            "key_is_free_tier": k.get("is_free_tier"),
            "checked_unix": time.time(),
        }
        return self.preflight_record

    def key_usage_usd(self) -> float | None:
        """Current usage on the key (read-only, free). Used for before/after batch accounting."""
        st, kb = self.transport("GET", f"{API}/key", self._headers(True), None, 60)
        return None if st != 200 else (kb.get("data") or {}).get("usage")

    # ------------------------------------------------------------------ completions
    def _payload(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> dict[str, Any]:
        p = OpenRouterClient(self.settings)._payload(messages, tools)
        # No `data_collection` override: the account's privacy settings decide (operator's choice).
        p["provider"] = {"only": [self.provider_slug], "allow_fallbacks": False, "require_parameters": True}
        p.pop("models", None)
        p.update(self.extra_payload)
        supported = set((self.preflight_record or {}).get("supported_parameters") or [])
        if tools and "tool_choice" in supported:
            # "auto" is also the API default; sent only where the endpoint lists the parameter, because
            # require_parameters would otherwise exclude the pinned endpoint (Flint lists no tool_choice).
            p["tool_choice"] = "auto"
        return p

    def _check_route(self, body: dict[str, Any]) -> None:
        prov = body.get("provider")
        model = str(body.get("model") or "")
        base = self.settings.model_id.removesuffix(":free")
        if prov != self.provider_name or not model.startswith(base):
            reason = f"unexpected route: provider={prov!r} model={model!r}"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)
        usage = body.get("usage")
        cost = None if not isinstance(usage, dict) else usage.get("cost")
        if cost is None:
            reason = "response carried no usage.cost; refusing to assume it was free"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)
        if float(cost) != 0.0:
            reason = f"response reported cost {cost} USD on a ':free' endpoint"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> ModelResponse:
        self.fuse.check()
        if not self.enabled:
            raise FreeOnlyError("FreeOpenRouterClient is disabled (enabled=False). No call made.")
        if self.preflight_record is None:
            raise FreeOnlyError("preflight() has not passed. No call made.")
        payload = self._payload(messages, tools)
        last_err = ""
        attempt, daily_waits = 0, 0
        while attempt <= self.max_retries:
            wait = self._last_call + self.min_interval_s - self.clock()
            if wait > 0:
                self.sleep(wait)
            self._last_call = self.clock()
            try:
                st, body = self.transport("POST", f"{API}/chat/completions", self._headers(True), payload,
                                          self.timeout_s)
            except (http.client.HTTPException, OSError, json.JSONDecodeError) as e:
                # Dropped/truncated connection (URLError and timeouts are OSErrors): no response was
                # accepted, so resend the SAME request. Batch key-usage before/after still catches a charge.
                last_err = f"transport {type(e).__name__}: {e}"
                attempt += 1
                self.sleep(min(60.0, 5.0 * 2 ** attempt))
                continue
            retryable = st == 429 or st >= 500 or (st == 200 and "error" in body and "choices" not in body)
            if st == 200 and "choices" in body:
                choice0 = body["choices"][0]
                if choice0.get("error"):
                    last_err = f"choice error: {choice0['error']}"
                    if "usage" in body:
                        self._check_route(body)
                    attempt += 1
                    self.sleep(min(60.0, 5.0 * 2 ** attempt))
                    continue
                self._check_route(body)
                resp = OpenRouterClient.parse_response(body)
                msg = choice0.get("message") or {}
                resp.metadata = {
                    "backend": "openrouter-free", "id": body.get("id"), "model": body.get("model"),
                    "provider": body.get("provider"), "finish_reason": choice0.get("finish_reason"),
                    "native_finish_reason": choice0.get("native_finish_reason"), "usage": body.get("usage"),
                    "reasoning": msg.get("reasoning"), "reasoning_details": msg.get("reasoning_details"),
                    "attempt": attempt,
                }
                return resp
            last_err = f"HTTP {st}: {json.dumps(body.get('error', body))[:500]}"
            reset = self._daily_reset(st, body)
            if reset is not None and daily_waits < self.max_daily_waits:
                # Daily free-model quota exhausted: pause until the reported reset (or next UTC midnight),
                # then retry the SAME request. The episode simply pauses; this attempt is not counted.
                daily_waits += 1
                self.daily_waits_total += 1
                self.sleep(max(60.0, reset - self.wall_clock() + 60.0))
                continue
            if not retryable:
                break
            attempt += 1
            self.sleep(min(60.0, 5.0 * 2 ** attempt))
        raise InfrastructureError(f"no usable response after {attempt} attempt(s): {last_err}")
