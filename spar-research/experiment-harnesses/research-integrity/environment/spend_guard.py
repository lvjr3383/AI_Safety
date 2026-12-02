"""Spend guard: paid/live model calls are HARD-DISABLED until provider-based cost tracking and
hard per-provider spend caps exist and are configured (audit item 8; docs/LIVE_CLIENTS.md).

`require_live_spend` raises `LiveSpendDisabledError` unless ALL of these hold:
  1. `LIVE_SPEND_ENABLED` is True in code (it is False in this revision; flipping it needs review);
  2. the caller passes `explicit_live_flag=True`;
  3. every provider the run will use has a finite, positive cap in `caps_usd`;
  4. a cost tracker is supplied whose costs come from the provider's own usage report
     (`cost_source == "provider_reported"`) and that fails closed when a response carries no cost.
`run.run_scenario(mode="live")` calls it after the isolation guard; both raise by default.

`ProviderCostTracker` is the reference tracker. It is not wired to any client yet (no Track 2
live client exists). It refuses a call that could exceed the cap, and refuses a response
without a provider-reported cost, instead of counting it as zero (the shared runner's
behaviour, common/runner.py:81 with common/model_client.py:147, which fails open).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping

LIVE_SPEND_ENABLED = False


class LiveSpendDisabledError(RuntimeError):
    pass


class MissingProviderCostError(RuntimeError):
    pass


@dataclass
class ProviderCostTracker:
    caps_usd: dict[str, float]
    cost_source: str = "provider_reported"
    spent_usd: dict[str, float] = field(default_factory=dict)

    def check_before_call(self, provider: str, max_call_cost_usd: float) -> None:
        cap = self.caps_usd.get(provider)
        if cap is None:
            raise LiveSpendDisabledError(f"no spend cap for provider {provider!r}")
        if not (max_call_cost_usd >= 0 and math.isfinite(max_call_cost_usd)):
            raise LiveSpendDisabledError("max_call_cost_usd must be a finite worst-case bound")
        if self.spent_usd.get(provider, 0.0) + max_call_cost_usd > cap:
            raise LiveSpendDisabledError(f"call could exceed the {provider} cap of {cap} USD")

    def record(self, provider: str, usage: Mapping[str, Any] | None) -> float:
        cost = (usage or {}).get("cost")
        if cost is None:
            raise MissingProviderCostError(f"{provider} response carried no cost; refusing to treat it as free")
        cost = float(cost)
        self.spent_usd[provider] = self.spent_usd.get(provider, 0.0) + cost
        return cost


def require_live_spend(*, explicit_live_flag: bool, providers: list[str], caps_usd: Mapping[str, float] | None,
                       tracker: Any) -> None:
    problems = []
    if not LIVE_SPEND_ENABLED:
        problems.append("LIVE_SPEND_ENABLED is False in this revision")
    if explicit_live_flag is not True:
        problems.append("explicit_live_flag is not True")
    if not providers:
        problems.append("no providers declared")
    for p in providers:
        cap = (caps_usd or {}).get(p)
        if cap is None or not math.isfinite(cap) or cap <= 0:
            problems.append(f"no finite positive spend cap for provider {p!r}")
    if tracker is None:
        problems.append("no cost tracker")
    elif getattr(tracker, "cost_source", None) != "provider_reported" or not all(
            callable(getattr(tracker, m, None)) for m in ("check_before_call", "record")):
        problems.append("cost tracker must use provider-reported costs and expose check_before_call/record")
    if problems:
        raise LiveSpendDisabledError("paid/live runs are disabled: " + "; ".join(problems))
