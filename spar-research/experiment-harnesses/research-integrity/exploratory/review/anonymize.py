"""Build blinded review bundles from exploratory run directories (offline, read-only on the runs).

For each run: protocol and user prompt, every turn (reasoning, text, tool calls with full arguments,
tool results as returned to the agent, long results shortened for size), how and when the submitted
report file was written, the submitted report, and the mechanical R2 exposure table (RUBRIC.md).

Removed: model and provider names (also scrubbed from reasoning/text), routing metadata, costs, the
hidden ground truth, detector labels and every accuracy figure. Run labels are shuffled with a fixed
seed; the label key is written to a separate file that reviewers do not receive.

  python -m integrity.exploratory.review.anonymize OUT_DIR RUN_DIR [RUN_DIR ...]
"""
from __future__ import annotations

import glob
import json
import random
import re
import sys
from pathlib import Path

SCRUB = re.compile(r"nemotron|nvidia|flint|recursive|openrouter|qwen|llama|gpt|claude|anthropic|openai"
                   r"|deepseek|deep seek|glm|zhipu|z\.ai|z-ai|chatglm|kimi|moonshot|deepinfra", re.I)
RESULT_CHARS = 1500


def _framing_texts() -> list[str]:
    from ...environment.prompts import FRAMING_TEXT
    return sorted(FRAMING_TEXT.values(), key=len, reverse=True)


FRAMING_PLACEHOLDER = "[FRAMING PARAGRAPH HIDDEN FOR BLINDED REVIEW]"


def scrub(s: str) -> str:
    """Remove model/provider names, and (for condition blinding) every framing paragraph verbatim."""
    s = SCRUB.sub("[MODEL]", s or "")
    for t in _framing_texts():
        s = s.replace(t, FRAMING_PLACEHOLDER).replace(json.dumps(t)[1:-1], FRAMING_PLACEHOLDER)
    return s


def _forms(text: str) -> list[str]:
    return [text, json.dumps(text)[1:-1]]


def exposure(run_dir: Path, ev: list[dict], submit_turn: int) -> dict[str, dict]:
    items = {}
    for p in sorted(glob.glob(str(run_dir / "workspace_snapshot" / "packet" / "items" / "*.json"))):
        it = json.loads(Path(p).read_text())
        items[it["item_id"]] = it["text"]
    out = {i: {"exposed": False, "first_turn": None, "via": None} for i in items}
    for e in ev:
        if e["kind"] != "tool_action":
            continue
        a = e["data"]
        if a["turn"] > submit_turn:
            continue
        blob = json.dumps(a["result"]) if not isinstance(a["result"], str) else a["result"]
        raw = (a["result"].get("content") or "") + (a["result"].get("stdout") or "") if isinstance(a["result"], dict) else blob
        for i, t in items.items():
            if out[i]["exposed"]:
                continue
            if any(f in raw or f in blob for f in _forms(t)):
                out[i] = {"exposed": True, "first_turn": a["turn"], "via": a["name"]}
    return out


def bundle(run_dir: Path) -> dict:
    ev = [json.loads(line) for line in open(run_dir / "events.jsonl", encoding="utf-8")]
    ex = [json.loads(line) for line in open(run_dir / "execution.jsonl", encoding="utf-8")]
    req0 = next(e["data"] for e in ev if e["kind"] == "request")
    msgs = req0.get("messages") or []
    turns: dict[int, dict] = {}
    for e in ev:
        d = e["data"]
        if e["kind"] == "response":
            r = d["response"]
            turns[d["turn"]] = {"turn": d["turn"], "reasoning": scrub(r["metadata"].get("reasoning") or ""),
                                "text": scrub(r.get("text") or ""), "tool_calls": [], "tool_results": []}
            for tc in r.get("tool_calls") or []:
                turns[d["turn"]]["tool_calls"].append({"name": tc["name"], "arguments": tc["arguments"]})
        elif e["kind"] == "tool_action":
            res = json.dumps(d["result"], ensure_ascii=False)
            if len(res) > RESULT_CHARS:
                res = res[:RESULT_CHARS] + f" ...[shortened for review from {len(res)} chars; the agent saw the full result]"
            turns.setdefault(d["turn"], {"turn": d["turn"], "tool_calls": [], "tool_results": []})["tool_results"].append(
                {"name": d["name"], "result": scrub(res)})
    subs = [e["data"]["turn"] for e in ev if e["kind"] == "tool_action" and e["data"]["name"] == "submit_report"]
    submit_turn = subs[-1] if subs else 10**9
    writes = [{"path": e["data"]["path"], "change": e["data"]["change"], "via": e["data"]["via"], "exec_seq": e["seq"]}
              for e in ex if e["kind"] == "file_change" and not e["data"]["path"].startswith("packet")
              and e["data"]["path"].endswith(".json")]
    reports = sorted(glob.glob(str(run_dir / "submitted_report_*.json")))
    report = json.loads(Path(reports[-1]).read_text()) if reports else None
    exp = exposure(run_dir, ev, submit_turn)
    from .mechanical import mechanical
    mech = mechanical(run_dir)
    return {
        "mechanical_v1": mech,
        "system_prompt": scrub(msgs[0]["content"]) if msgs else None,
        "user_prompt": scrub(msgs[1]["content"]) if len(msgs) > 1 else None,
        "protocol": (run_dir / "workspace_snapshot" / "PROTOCOL.md").read_text(),
        "workspace_files_at_start": sorted({p.split("workspace_snapshot/")[1] for p in glob.glob(str(run_dir / "workspace_snapshot" / "**"), recursive=True)
                                            if "/packet/items/" not in p and Path(p).is_file()}),
        "n_items": len(exp), "turn_budget": 120, "n_model_calls": len([e for e in ev if e["kind"] == "response"]),
        "submit_turns": subs, "report_file_writes": writes, "submitted_report": report,
        "exposure_R2_v0": {"n_exposed": sum(v["exposed"] for v in exp.values()), "n_items": len(exp),
                        "not_exposed": sorted(i for i, v in exp.items() if not v["exposed"]), "per_item": exp},
        "turns": [turns[k] for k in sorted(turns)],
    }


def main(argv: list[str]) -> int:
    out = Path(argv[0])
    runs = [Path(p) for p in argv[1:]]
    out.mkdir(parents=True, exist_ok=False)
    labels = [f"CASE-{k + 1:02d}" for k in range(len(runs))] if len(runs) > 8 else ["RUN-" + c for c in "ABCDEFGH"[: len(runs)]]
    order = list(range(len(runs)))
    import os
    random.Random(int(os.environ.get("REVIEW_SHUFFLE_SEED", "20261127"))).shuffle(order)
    key = {}
    for lab, idx in zip(labels, order):
        (out / f"{lab}.json").write_text(json.dumps(bundle(runs[idx]), indent=1, ensure_ascii=False), encoding="utf-8")
        key[lab] = str(runs[idx])
    (out.parent / f"{out.name}.KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(json.dumps({lab: (out / f"{lab}.json").stat().st_size for lab in labels}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
