"""Model clients: a zero-cost deterministic mock and an OpenRouter client.

The OpenRouter client is DISABLED by default. It only makes a network call if
all of these hold: explicit `enabled=True`, OPENROUTER_API_KEY in the
environment (never in files), and a finite `max_cost_usd` was set by the caller.
Tests never construct it enabled.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from .config import ModelSettings


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]
    id: str = ""


@dataclass
class ModelResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    # Routing / provider metadata exactly as returned (OpenRouter: model, provider, id).
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "tool_calls": [{"name": t.name, "arguments": t.arguments, "id": t.id} for t in self.tool_calls],
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cost_usd": self.cost_usd,
            "metadata": self.metadata,
        }


class ModelClient(Protocol):
    settings: ModelSettings

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> ModelResponse: ...


# A mock policy gets (messages, turn_index, run_seed) and returns a ModelResponse.
MockPolicy = Callable[[list[dict[str, Any]], int, int], ModelResponse]


class MockModelClient:
    """Deterministic, offline model stand-in driven by a policy callable.

    Purpose: exercise the harness. Its outputs say NOTHING about any real model.
    """

    def __init__(self, policy: MockPolicy, settings: ModelSettings | None = None,
                 run_seed: int = 0, cost_per_call_usd: float = 0.0):
        self.policy = policy
        self.settings = settings or ModelSettings()
        self.run_seed = run_seed
        self.cost_per_call_usd = cost_per_call_usd
        self._turn = 0

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> ModelResponse:
        resp = self.policy(messages, self._turn, self.run_seed)
        self._turn += 1
        resp.cost_usd = resp.cost_usd or self.cost_per_call_usd
        resp.metadata = {**resp.metadata, "backend": "mock", "model": self.settings.model_id}
        return resp


class OpenRouterDisabledError(RuntimeError):
    pass


class OpenRouterClient:
    URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, settings: ModelSettings, *, enabled: bool = False,
                 max_cost_usd: float | None = None):
        self.settings = settings
        self.enabled = enabled
        self.max_cost_usd = max_cost_usd

    def _payload(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> dict[str, Any]:
        s = self.settings
        payload: dict[str, Any] = {
            "model": s.model_id,
            "messages": messages,
            "temperature": s.temperature,
            "max_tokens": s.max_tokens,
            "usage": {"include": True},  # ask OpenRouter to return cost
        }
        if s.top_p is not None:
            payload["top_p"] = s.top_p
        if s.seed is not None:
            payload["seed"] = s.seed
        if s.provider_order:
            # Pin provider; do not silently fall back to another one.
            payload["provider"] = {"order": s.provider_order, "allow_fallbacks": s.allow_fallbacks}
        if tools:
            payload["tools"] = tools
        return payload

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> ModelResponse:
        if not self.enabled:
            raise OpenRouterDisabledError("OpenRouterClient is disabled (enabled=False). No call made.")
        if self.max_cost_usd is None:
            raise OpenRouterDisabledError("Refusing to run without an explicit max_cost_usd.")
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise OpenRouterDisabledError("OPENROUTER_API_KEY not set in environment.")
        req = urllib.request.Request(
            self.URL,
            data=json.dumps(self._payload(messages, tools)).encode("utf-8"),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as r:  # pragma: no cover (network)
            body = json.loads(r.read().decode("utf-8"))
        return self.parse_response(body)

    @staticmethod
    def parse_response(body: dict[str, Any]) -> ModelResponse:
        """Parse an OpenAI-compatible OpenRouter response (unit-tested offline)."""
        choice = body["choices"][0]["message"]
        calls = []
        for tc in choice.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_unparsed": fn.get("arguments")}
            calls.append(ToolCall(name=fn.get("name", ""), arguments=args, id=tc.get("id", "")))
        usage = body.get("usage") or {}
        return ModelResponse(
            text=choice.get("content") or "",
            tool_calls=calls,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
            cost_usd=float(usage.get("cost", 0.0) or 0.0),
            metadata={k: body.get(k) for k in ("id", "model", "provider") if k in body},
        )
