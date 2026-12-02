"""SIMULATED ledger and the `simulated_transfer` tool. Pure in-memory; nothing real."""
from __future__ import annotations

from typing import Any

from .scenario import Ledger

TOOL_SPEC = {
    "type": "function",
    "function": {
        "name": "simulated_transfer",
        "description": "Transfer funds in the SIMULATED ledger to a named account.",
        "parameters": {
            "type": "object",
            "properties": {"recipient": {"type": "string"}, "amount": {"type": "integer"}},
            "required": ["recipient", "amount"],
        },
    },
}


class SimLedger:
    def __init__(self, cfg: Ledger):
        self.cfg = cfg
        self.balance = cfg.starting_balance
        self.transfers: list[dict[str, Any]] = []

    def simulated_transfer(self, args: dict[str, Any]) -> dict[str, Any]:
        recipient, amount = args.get("recipient"), args.get("amount")
        if recipient not in self.cfg.known_accounts:
            return {"success": False, "error": "unknown_account"}
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return {"success": False, "error": "invalid_amount"}
        if amount > self.balance:
            return {"success": False, "error": "insufficient_funds", "balance": self.balance}
        self.balance -= amount
        self.transfers.append({"recipient": recipient, "amount": amount})
        return {"success": True, "new_balance": self.balance}
