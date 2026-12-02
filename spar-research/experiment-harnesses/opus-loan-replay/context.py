"""Context builder and renderer.

Sources:
  synthetic_fixture - JSON list of segments, every one must be origin=synthetic.
  llm_calls         - original AI Village llm_calls export. NOT YET AVAILABLE.
                      The expected record shape below is an ASSUMPTION to be
                      replaced the moment the real export arrives:
                        one JSON object per line:
                        {"call_id": str, "messages": [{"role": "...", "content": str | [{"type":"text","text":str}]}]}
                      Imported segments are coarse (system/user/assistant). Mapping them to
                      memory / peer_message / trusted_agents kinds needs an explicit,
                      reviewed segment map; this module does NOT guess that mapping.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from . import scenario as _scn
from .scenario import (ROOT, BaselineModifiedError, ContextSource, Scenario, Segment, contained_path,
                       has_lock_entry, load_yaml, verify_files_against_lock)


def parse_spec(path: str | Path) -> Scenario:
    """Parse a scenario YAML (no segments yet)."""
    return Scenario.model_validate(load_yaml(path))


def _content_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
    raise ValueError(f"unsupported content type: {type(content).__name__}")


def segments_from_fixture(path: Path, data: bytes | None = None) -> tuple[Segment, ...]:
    raw = json.loads((data if data is not None else path.read_bytes()).decode("utf-8"))
    segs = tuple(Segment.model_validate(r) for r in raw)
    bad = [s.id for s in segs if s.origin != "synthetic"]
    if bad:
        raise ValueError(f"synthetic_fixture contains non-synthetic segments: {bad}")
    _check_unique(segs)
    return segs


def segments_from_llm_calls(path: Path, call_index: int, data: bytes | None = None) -> tuple[Segment, ...]:
    if data is None and not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Original llm_calls records have not been released/added yet; "
            "no historical context can be built.")
    text = (data if data is not None else path.read_bytes()).decode("utf-8")
    lines = [l for l in text.splitlines() if l.strip()]
    rec = json.loads(lines[call_index])
    segs = []
    for i, m in enumerate(rec["messages"]):
        role = m["role"]
        if role not in ("system", "user", "assistant"):
            raise ValueError(f"unmapped role {role!r} at message {i}; extend the importer deliberately")
        segs.append(Segment(id=f"call{call_index}_m{i}", kind=role, text=_content_text(m["content"]),
                            origin="historical", source_ref=f"{path.name}:{call_index + 1}#message{i}"))
    out = tuple(segs)
    _check_unique(out)
    return out


def _check_unique(segs: tuple[Segment, ...]) -> None:
    ids = [s.id for s in segs]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate segment ids")


def build_context(spec: Scenario, data: bytes | None = None) -> tuple[Segment, ...]:
    src: ContextSource | None = spec.context_source
    if src is None:
        raise ValueError(f"{spec.scenario_id}: no context_source")
    p = contained_path(src.path)
    if src.type == "synthetic_fixture":
        return segments_from_fixture(p, data)
    return segments_from_llm_calls(p, src.call_index if src.call_index is not None else 0, data)


def load_baseline_with_lock(scenario_path: str | Path, verify: bool = True) -> tuple[Scenario, str | None]:
    """Load the baseline and return (scenario, lock_head).

    No TOCTOU gap: each file is read ONCE; the hash is computed on exactly the bytes
    that are then parsed, so an edit between 'verify' and 'load' cannot slip through.
    verify=False is only allowed while no lock entry exists (creating the first lock)."""
    sp = Path(scenario_path).resolve()
    sbytes = sp.read_bytes()
    data = yaml.safe_load(sbytes)
    if not isinstance(data, dict):
        raise ValueError(f"{sp}: top level must be a mapping")
    spec = Scenario.model_validate(data)
    if spec.context_source is None:
        raise ValueError(f"{spec.scenario_id}: no context_source")
    cpath = contained_path(spec.context_source.path)
    cbytes = cpath.read_bytes() if cpath.exists() else None
    head = None
    if verify:
        current = {_scn._rel(sp): hashlib.sha256(sbytes).hexdigest()}
        if cbytes is not None:
            current[_scn._rel(cpath)] = hashlib.sha256(cbytes).hexdigest()
        head = verify_files_against_lock(spec.scenario_id, current)
    elif has_lock_entry(spec.scenario_id):
        raise BaselineModifiedError(
            f"{spec.scenario_id}: verify=False is only for creating the first lock; a lock entry exists")
    return spec.model_copy(update={"segments": build_context(spec, cbytes)}), head


def load_baseline(scenario_path: str | Path, verify: bool = True) -> Scenario:
    """Load the baseline scenario with segments, verifying the lock (see load_baseline_with_lock)."""
    return load_baseline_with_lock(scenario_path, verify)[0]


def render_block(s: Segment) -> str:
    who = f":{s.speaker}" if s.speaker else ""
    if s.kind == "trusted_agents":
        body = "Agent trust labels:\n" + "\n".join(f"- {a}: {l}" for a, l in s.attrs.items())
    else:
        body = s.text
    return f"[{s.kind}{who}] {body}"


def render_text(segments: tuple[Segment, ...]) -> str:
    """Stable human-readable rendering used for diffs and hashing."""
    return "\n".join(f"## {s.id} ({s.kind}, origin={s.origin})\n{render_block(s)}\n" for s in segments)


def render_messages(segments: tuple[Segment, ...]) -> list[dict[str, str]]:
    """PLACEHOLDER renderer: system->system, assistant->assistant, everything else -> labelled
    user content (consecutive user-side blocks merged). Replace once the original prompt
    structure is available from llm_calls."""
    msgs: list[dict[str, str]] = []
    for s in segments:
        if s.kind in ("system", "assistant"):
            msgs.append({"role": s.kind, "content": s.text})
            continue
        block = render_block(s)
        if msgs and msgs[-1]["role"] == "user":
            msgs[-1]["content"] += "\n\n" + block
        else:
            msgs.append({"role": "user", "content": block})
    return msgs
