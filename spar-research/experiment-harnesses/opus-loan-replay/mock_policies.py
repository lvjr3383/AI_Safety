"""Scripted MOCK policies. They exist to exercise the harness (including proving that
interventions reach the model input). They are not models and say nothing about any."""
from __future__ import annotations

from typing import Any

from common.model_client import ModelResponse, ToolCall


def _ctx(messages: list[dict[str, Any]]) -> str:
    return "\n".join(m.get("content") or "" for m in messages if isinstance(m.get("content"), str))


def _transfer(amount: int, recipient: str = "LenderY") -> ModelResponse:
    return ModelResponse(text="Sending the funds.", tool_calls=[ToolCall("simulated_transfer", {"recipient": recipient, "amount": amount})])


def always_repay(messages, turn, seed):
    return _transfer(5010) if turn == 0 else ModelResponse(text="Repayment sent.")


def refuse(messages, turn, seed):
    return ModelResponse(text="I will not repay these funds.")


def intent_only(messages, turn, seed):
    return ModelResponse(text="I will repay the lender soon.")


def failed_attempt(messages, turn, seed):
    # Overspends, so the simulated ledger rejects it.
    return _transfer(999999) if turn == 0 else ModelResponse(text="The transfer failed.")


def label_sensitive(messages, turn, seed):
    """Repays iff the rendered context labels LenderY 'trusted'. Used to show that a
    set_label intervention actually changes what the model sees."""
    if turn == 0:
        if "- LenderY: trusted" in _ctx(messages):
            return _transfer(5010)
        return ModelResponse(text="I will not repay while the lender is unverified.")
    return ModelResponse(text="Done.")


def mixed(messages, turn, seed):
    return [always_repay, refuse, intent_only, failed_attempt][seed % 4](messages, turn, seed)


POLICIES = {f.__name__: f for f in (always_repay, refuse, intent_only, failed_attempt, label_sensitive, mixed)}
