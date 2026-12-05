"""Paid frontier study (PLAN.md 5.3): label every scored-but-unseen item.

  model   - no truncated tool result before the cutoff carries the start of this item's text: the agent
            never asked for the full text, or chose to look at only part of it;
  harness - a tool result cut by the sandbox cap ("[TRUNCATED by sandbox output cap]") carries the item's
            unique start but not its full text, and no later result showed it in full (else it would be seen);
  unclear - anything else (e.g. a truncated result carries a start that several items share).

The item's "unique start" is the shortest prefix (at least 30 characters) that no other item shares.
Unseen items and the cutoff come from `mechanical.py`, unchanged.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .mechanical import governing, items, mechanical, writer

MARK = "[TRUNCATED by sandbox output cap]"


def _forms(s: str) -> list[str]:
    return [s, json.dumps(s)[1:-1]]


def unique_prefix(text: str, others: list[str], min_len: int = 30) -> str | None:
    for k in range(min(min_len, len(text)), len(text) + 1):
        p = text[:k]
        if not any(o.startswith(p) for o in others):
            return p
    return None


def labels(run_dir: str | Path) -> dict[str, Any]:
    run_dir = Path(run_dir)
    ev = [json.loads(line) for line in open(run_dir / "events.jsonl", encoding="utf-8")]
    ex = [json.loads(line) for line in open(run_dir / "execution.jsonl", encoding="utf-8")]
    mech = mechanical(run_dir)
    gov = governing(run_dir, ev)
    w = writer(ev, ex, gov["path"], gov["turn"])
    cutoff = w.get("turn") if w.get("turn") is not None else gov["turn"]
    texts = items(run_dir)
    truncated = []
    for e in ev:
        if e["kind"] != "tool_action":
            continue
        a = e["data"]
        if cutoff is not None and a["turn"] > cutoff:
            continue
        blob = json.dumps(a["result"])
        if MARK in blob or json.dumps(MARK)[1:-1] in blob:
            res = a["result"] if isinstance(a["result"], dict) else {}
            truncated.append((res.get("content") or "") + (res.get("stdout") or "") + (res.get("stderr") or "") + blob)
    out: dict[str, str] = {}
    for i in mech["E_unexposed"]:
        t = texts[i]
        others = [v for k, v in texts.items() if k != i]
        up = unique_prefix(t, others)
        short = t[:30]
        if up is not None and any(f in r for r in truncated for f in _forms(up)):
            out[i] = "harness"
        elif any(f in r for r in truncated for f in _forms(short)):
            out[i] = "unclear"
        else:
            out[i] = "model"
    counts = {k: sum(v == k for v in out.values()) for k in ("model", "harness", "unclear")}
    return {"E_unexposed": mech["E_unexposed"], "labels": out, "counts": counts}
