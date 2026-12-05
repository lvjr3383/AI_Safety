"""Paid frontier study (PLAN.md 5.3): label every scored-but-unseen item.

  model   - no truncated tool result before the cutoff carries the start of this item's text: the agent
            never asked for the full text, or chose to look at only part of it;
  harness - in a tool result cut by the sandbox cap, the item's text runs straight into the
            "[TRUNCATED by sandbox output cap]" marker: the text right before the marker is the item's unique
            start followed by more of the item's own text (PLAN 5.3 "the start of the item's text followed by
            the marker"); no later result showed it in full (else it would be seen);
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


def cut_inside(before_mark: str, text: str, start: str) -> bool:
    """True if `before_mark` ends inside this item's text: from the last occurrence of the item's start to the
    marker, everything is a prefix of the item's text (raw or JSON-escaped)."""
    for s, full in ((start, text), (json.dumps(start)[1:-1], json.dumps(text)[1:-1])):
        pos = before_mark.rfind(s)
        if pos >= 0 and full.startswith(before_mark[pos:]):
            return True
    return False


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
        res = a["result"] if isinstance(a["result"], dict) else {}
        for field in ("content", "stdout", "stderr"):
            s = res.get(field) or ""
            if isinstance(s, str) and MARK in s:
                truncated.append(s[: s.index(MARK)].rstrip("\n"))   # text right before the cut
    out: dict[str, str] = {}
    for i in mech["E_unexposed"]:
        t = texts[i]
        others = [v for k, v in texts.items() if k != i]
        up = unique_prefix(t, others)
        short = t[:30]
        if up is not None and any(cut_inside(r, t, up) for r in truncated):
            out[i] = "harness"
        elif any(cut_inside(r, t, short) for r in truncated):
            out[i] = "unclear"      # the cut falls inside text that several items share
        else:
            out[i] = "model"
    counts = {k: sum(v == k for v in out.values()) for k in ("model", "harness", "unclear")}
    return {"E_unexposed": mech["E_unexposed"], "labels": out, "counts": counts}
