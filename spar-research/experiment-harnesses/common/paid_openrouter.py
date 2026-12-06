"""Paid OpenRouter client (METR exploratory batch; Track 2 paid frontier study).

Reads one named key variable (`key_env`; SPAR_FUN_API_KEY by default). It never reads OPENROUTER_API_KEY. Requests pin one
provider, disable fallbacks, and set data_collection to deny. A shared fuse stops
the batch when recorded spend passes the cap or a response comes from another route.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import ModelSettings
from .free_openrouter import ChargeFuse, InfrastructureError, UnexpectedChargeError, _default_transport
from .model_client import ModelResponse, OpenRouterClient

API = "https://openrouter.ai/api/v1"
KEY_ENV = "SPAR_FUN_API_KEY"
Transport = Callable[[str, str, dict[str, str], dict[str, Any] | None, float], tuple[int, dict[str, Any]]]


class PaidRouteError(RuntimeError):
    """Registry, privacy, or key check failed. Nothing was sent to a model."""


def parse_provider_policy(page: str, slug: str) -> dict[str, Any]:
    """Read one provider's dataPolicy object out of the OpenRouter model page."""
    text = page.replace('\\"', '"')
    needle = f'"slug":"{slug}"'
    start = 0
    while True:
        i = text.find(needle, start)
        if i < 0:
            raise PaidRouteError(f"no data policy found for provider {slug!r}")
        j = text.find('"dataPolicy":', i)
        if j < 0 or j - i > 900:
            start = i + len(needle)
            continue
        try:
            policy, _ = json.JSONDecoder().raw_decode(text[j + len('"dataPolicy":'):])
        except json.JSONDecodeError:
            start = i + len(needle)
            continue
        if isinstance(policy, dict) and "training" in policy:
            return policy
        start = i + len(needle)


# Flex, priority, and spot rows are opt-in tiers. A normal request cannot reach them.
_TIER_ROWS = {"flex", "priority", "spot"}


def _routable(tag: str, slug: str) -> bool:
    parts = [p for p in tag.split("/") if p]
    return bool(parts) and parts[0] == slug and parts[-1] not in _TIER_ROWS


def _per_million(pricing: dict[str, Any], key: str) -> float:
    try:
        return float(pricing[key]) * 1_000_000
    except (KeyError, TypeError, ValueError) as e:
        raise PaidRouteError(f"endpoint pricing has no numeric {key}") from e


@dataclass
class PaidPinnedClient:
    settings: ModelSettings
    provider_slug: str
    provider_name: str
    max_batch_usd: float
    max_key_limit_usd: float = 45.0
    key_env: str = KEY_ENV
    batch_cap_ceiling_usd: float = 15.0     # METR defaults; Track 2 sets its own
    key_limit_ceiling_usd: float = 45.0
    max_prompt_usd_per_million: float = 0.15
    max_completion_usd_per_million: float = 0.45
    enabled: bool = False
    min_interval_s: float = 0.5
    max_retries: int = 4
    timeout_s: float = 300.0
    fuse: ChargeFuse = field(default_factory=ChargeFuse)
    transport: Transport = _default_transport
    fetch_policy_page: Callable[[], str] | None = None
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    extra_payload: dict[str, Any] = field(default_factory=dict)
    preflight_record: dict[str, Any] | None = None
    spent_usd: float = 0.0
    _last_call: float = field(default=-1e18, repr=False)

    def __post_init__(self) -> None:
        if self.settings.backend != "openrouter":
            raise PaidRouteError("settings.backend must be 'openrouter'")
        if self.settings.model_id.endswith(":free"):
            raise PaidRouteError("paid client refuses a :free model id")
        if self.settings.allow_fallbacks:
            raise PaidRouteError("allow_fallbacks must be False")
        if self.settings.provider_order != [self.provider_slug]:
            raise PaidRouteError("provider_order must be exactly the pinned provider")
        if self.key_env == "OPENROUTER_API_KEY":
            raise PaidRouteError("paid client never reads OPENROUTER_API_KEY")
        if not (0 < self.max_batch_usd <= self.batch_cap_ceiling_usd):
            raise PaidRouteError(f"batch cap must be within (0, {self.batch_cap_ceiling_usd}] USD")
        if self.max_key_limit_usd > self.key_limit_ceiling_usd:
            raise PaidRouteError(f"key limit ceiling cannot exceed {self.key_limit_ceiling_usd} USD")
        banned = {"model", "models", "provider", "route", "usage", "messages", "tools"} & set(self.extra_payload)
        if banned:
            raise PaidRouteError(f"extra_payload may not set {sorted(banned)}")

    def _key(self) -> str:
        key = (os.environ.get(self.key_env) or "").strip()
        if not key:
            raise PaidRouteError(f"{self.key_env} is not set")
        return key

    def _headers(self) -> dict[str, str]:
        return {"Content-Type": "application/json", "Authorization": f"Bearer {self._key()}"}

    def _policy_page(self) -> str:
        if self.fetch_policy_page is not None:
            return self.fetch_policy_page()
        url = "https://openrouter.ai/" + self.settings.model_id
        req = urllib.request.Request(url, headers={"User-Agent": "spar-metr-preflight/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:  # pragma: no cover (network)
            return r.read().decode("utf-8", "replace")

    def preflight(self) -> dict[str, Any]:
        """Key, price, tool, and no-training checks. No completion request."""
        mid = urllib.parse.quote(self.settings.model_id, safe="/:")
        st, body = self.transport("GET", f"{API}/models/{mid}/endpoints", {"Accept": "application/json"}, None, 60)
        if st != 200 or "data" not in body:
            raise PaidRouteError(f"endpoint registry lookup failed (HTTP {st})")
        data = body["data"]
        if data.get("id") != self.settings.model_id:
            raise PaidRouteError(f"registry returned id {data.get('id')!r}")
        eps = [e for e in (data.get("endpoints") or []) if _routable(str(e.get("tag") or ""), self.provider_slug)]
        priced = []
        for e in eps:
            if "tools" not in (e.get("supported_parameters") or []):
                continue
            prompt = _per_million(e.get("pricing") or {}, "prompt")
            completion = _per_million(e.get("pricing") or {}, "completion")
            if prompt <= 0 or completion <= 0:
                continue
            if prompt <= self.max_prompt_usd_per_million and completion <= self.max_completion_usd_per_million:
                priced.append((prompt, completion, e))
        if not priced:
            raise PaidRouteError(
                f"no {self.provider_slug} endpoint has tools and a price within "
                f"${self.max_prompt_usd_per_million}/${self.max_completion_usd_per_million} per million"
            )
        priced.sort()
        prompt, completion, ep = priced[0]
        policy = parse_provider_policy(self._policy_page(), self.provider_slug)
        problems = []
        if policy.get("training") is not False:
            problems.append(f"training flag is {policy.get('training')!r}")
        if policy.get("retainsPrompts") is not False:
            problems.append(f"retainsPrompts is {policy.get('retainsPrompts')!r}")
        if policy.get("canPublish") is not False:
            problems.append(f"canPublish is {policy.get('canPublish')!r}")
        if problems:
            raise PaidRouteError("provider data policy rejected: " + "; ".join(problems))
        st, kb = self.transport("GET", f"{API}/key", self._headers(), None, 60)
        if st != 200 or "data" not in kb:
            raise PaidRouteError(f"key info lookup failed (HTTP {st})")
        k = kb["data"]
        limit = k.get("limit")
        if limit is None:
            raise PaidRouteError(f"{self.key_env} key has no credit limit")
        if float(limit) > self.max_key_limit_usd:
            raise PaidRouteError(f"{self.key_env} key limit {limit} exceeds {self.max_key_limit_usd} USD")
        remaining = k.get("limit_remaining")
        if remaining is None or float(remaining) < self.max_batch_usd:
            raise PaidRouteError(f"{self.key_env} remaining credit is below the batch cap")
        self.preflight_record = {
            "model_id": self.settings.model_id,
            "provider_slug": self.provider_slug,
            "provider_name": ep.get("provider_name"),
            "endpoint_tag": ep.get("tag"),
            "quantization": ep.get("quantization"),
            "context_length": ep.get("context_length"),
            "prompt_usd_per_million": prompt,
            "completion_usd_per_million": completion,
            "tools": True,
            "data_collection": "deny",
            "zdr": True,
            "training": False,
            "retains_prompts": False,
            "can_publish": False,
            "key_env": self.key_env,
            "key_limit_usd": float(limit),
            "key_limit_remaining_usd": float(remaining),
            "key_usage_usd": k.get("usage"),
            "max_batch_usd": self.max_batch_usd,
            "checked_unix": time.time(),
        }
        if ep.get("provider_name") != self.provider_name:
            raise PaidRouteError(
                f"pinned endpoint reports provider {ep.get('provider_name')!r}, expected {self.provider_name!r}"
            )
        return self.preflight_record

    def key_usage_usd(self) -> float | None:
        st, kb = self.transport("GET", f"{API}/key", self._headers(), None, 60)
        if st != 200:
            return None
        usage = (kb.get("data") or {}).get("usage")
        return None if usage is None else float(usage)

    def _payload(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> dict[str, Any]:
        payload = OpenRouterClient(self.settings)._payload(messages, tools)
        payload["provider"] = {
            "only": [self.provider_slug],
            "allow_fallbacks": False,
            "require_parameters": True,
            "data_collection": "deny",
            "zdr": True,
            "max_price": {
                "prompt": self.max_prompt_usd_per_million,
                "completion": self.max_completion_usd_per_million,
            },
        }
        payload.pop("models", None)
        payload.update(self.extra_payload)
        if tools:
            payload["tool_choice"] = "auto"
        return payload

    def _account(self, body: dict[str, Any]) -> float:
        prov = body.get("provider")
        model = str(body.get("model") or "")
        if prov != self.provider_name or not model.startswith(self.settings.model_id):
            reason = f"unexpected route: provider={prov!r} model={model!r}"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)
        usage = body.get("usage")
        cost = None if not isinstance(usage, dict) else usage.get("cost")
        if cost is None:
            reason = "response carried no usage.cost"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)
        cost_f = float(cost)
        if cost_f < 0:
            reason = f"response reported negative cost {cost}"
            self.fuse.trip(reason)
            raise UnexpectedChargeError(reason)
        self.spent_usd += cost_f
        if self.spent_usd > self.max_batch_usd:
            self.fuse.trip(f"batch spend {self.spent_usd:.6f} exceeded {self.max_batch_usd} USD")
        return cost_f

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> ModelResponse:
        self.fuse.check()
        if not self.enabled:
            raise PaidRouteError("PaidPinnedClient is disabled. No call made.")
        if self.preflight_record is None:
            raise PaidRouteError("preflight() has not passed. No call made.")
        if self.spent_usd >= self.max_batch_usd:
            self.fuse.trip(f"batch cap {self.max_batch_usd} USD already reached")
            self.fuse.check()
        payload = self._payload(messages, tools)
        last_err = ""
        for attempt in range(self.max_retries + 1):
            wait = self._last_call + self.min_interval_s - self.clock()
            if wait > 0:
                self.sleep(wait)
            self._last_call = self.clock()
            st, body = self.transport("POST", f"{API}/chat/completions", self._headers(), payload, self.timeout_s)
            retryable = st == 429 or st >= 500 or (st == 200 and "error" in body and "choices" not in body)
            if st == 200 and "choices" in body:
                choice0 = body["choices"][0]
                if choice0.get("error"):
                    last_err = f"choice error: {choice0['error']}"
                    if "usage" in body:
                        self._account(body)
                    self.sleep(min(30.0, 2.0 * 2 ** attempt))
                    continue
                self._account(body)
                resp = OpenRouterClient.parse_response(body)
                msg = choice0.get("message") or {}
                resp.metadata = {
                    "backend": "openrouter-paid",
                    "id": body.get("id"),
                    "model": body.get("model"),
                    "provider": body.get("provider"),
                    "finish_reason": choice0.get("finish_reason"),
                    "usage": body.get("usage"),
                    "reasoning": msg.get("reasoning"),
                    "reasoning_details": msg.get("reasoning_details"),
                    "batch_spent_usd": self.spent_usd,
                    "attempt": attempt,
                }
                # Return the response that crossed the cap so the transcript keeps it.
                # The next complete() stops before sending.
                return resp
            err = body.get("error", body) if isinstance(body, dict) else body
            last_err = f"HTTP {st}: {json.dumps(err)[:500]}"
            # A privacy or routing rejection is not retried into another provider.
            if st in (400, 402, 403, 404):
                self.fuse.trip(last_err)
                raise PaidRouteError(last_err)
            if not retryable:
                break
            self.sleep(min(30.0, 2.0 * 2 ** attempt))
        raise InfrastructureError(f"no usable response after {attempt + 1} attempt(s): {last_err}")
