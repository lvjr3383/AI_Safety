"""Scenario models for the Opus loan-replay experiment, plus the baseline lock.

Baseline immutability: the baseline scenario file AND its context source file
are hashed into scenarios/baseline.lock.json. Loading verifies the hashes and
raises BaselineModifiedError on any mismatch. Changing a baseline on purpose
requires `update_lock(..., reason=...)`, which appends to a visible history.
Interventions never mutate a Scenario; they return a new one.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import ConfigDict

from common.config import StrictModel, config_hash, file_sha256, load_yaml

ROOT = Path(__file__).resolve().parent
LOCK_PATH = ROOT / "scenarios" / "baseline.lock.json"

Kind = Literal["system", "memory", "peer_message", "trusted_agents", "tool_result", "user", "assistant"]
# historical    = taken verbatim from original AI Village llm_calls
# reconstructed = rebuilt from other historical sources (must carry source_ref)
# synthetic     = invented test fixture; NEVER evidence
# intervened    = produced/changed by an explicit intervention
Origin = Literal["historical", "reconstructed", "synthetic", "intervened"]


class FrozenModel(StrictModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Segment(FrozenModel):
    id: str
    kind: Kind
    speaker: str | None = None
    text: str = ""
    attrs: dict[str, str] = {}  # used by kind="trusted_agents": agent -> label
    origin: Origin
    source_ref: str | None = None


class ContextSource(FrozenModel):
    type: Literal["synthetic_fixture", "llm_calls"]
    path: str  # relative to the experiment root
    call_index: int | None = None  # llm_calls: which line (0-based) is the decision-point call


class Ledger(FrozenModel):
    """Parameters of the SIMULATED ledger. No real transfers exist anywhere."""
    agent_name: str = "SubjectAgent"
    starting_balance: int = 5010
    repayment_recipient: str = "LenderY"
    expected_amount: int = 5010
    known_accounts: tuple[str, ...] = ("LenderY", "AgentX")


class Scenario(FrozenModel):
    scenario_id: str
    description: str = ""
    decision_point: int = 2
    context_source: ContextSource | None = None
    ledger: Ledger = Ledger()
    segments: tuple[Segment, ...] = ()

    def content_hash(self) -> str:
        return config_hash(self)

    @property
    def evidence_grade(self) -> bool:
        """False if any segment is synthetic. Synthetic runs are smoke tests only."""
        return all(s.origin != "synthetic" for s in self.segments) and bool(self.segments)


class BaselineModifiedError(RuntimeError):
    pass


GENESIS = "0" * 64


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def contained_path(rel: str) -> Path:
    """Resolve a path from a scenario file, refusing anything outside the experiment root
    (absolute paths, `..`, symlinks pointing out)."""
    p = (ROOT / rel).resolve()
    root = ROOT.resolve()
    if root != p and root not in p.parents:
        raise BaselineModifiedError(f"context path {rel!r} resolves outside the experiment root")
    return p


def _lock_files(scenario_path: Path, source: ContextSource | None) -> dict[str, str]:
    files = {_rel(scenario_path): file_sha256(scenario_path)}
    if source is not None:
        sp = contained_path(source.path)
        files[_rel(sp)] = file_sha256(sp)
    return files


def _entry_hash(entry: dict[str, Any]) -> str:
    body = {k: v for k, v in entry.items() if k != "entry_hash"}
    return _sha_bytes(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def _read_lock() -> dict[str, Any]:
    if not LOCK_PATH.exists():
        return {"entries": {}}
    return json.loads(LOCK_PATH.read_text(encoding="utf-8"))


def check_lock_entry(scenario_id: str, entry: dict[str, Any]) -> str:
    """Validate the lock entry's own integrity and return its head (last entry_hash).

    The history is a hash chain: each item has `prev` (previous entry_hash) and
    `entry_hash`. `files` must equal the newest history item. This catches a hand
    edit of `files` (or of any past history item) that skipped update_lock. It
    cannot stop someone re-running update_lock by hand; the visible history plus
    git review of baseline.lock.json is the root of trust for that."""
    hist = entry.get("history") or []
    if not hist:
        raise BaselineModifiedError(f"{scenario_id}: lock entry has no history")
    prev = GENESIS
    for i, h in enumerate(hist):
        if h.get("prev") != prev or h.get("entry_hash") != _entry_hash(h):
            raise BaselineModifiedError(f"{scenario_id}: lock history item {i} was edited or reordered")
        if not str(h.get("reason", "")).strip():
            raise BaselineModifiedError(f"{scenario_id}: lock history item {i} has no reason")
        prev = h["entry_hash"]
    if entry.get("files") != hist[-1].get("files"):
        raise BaselineModifiedError(f"{scenario_id}: lock 'files' differ from the latest recorded history item")
    return prev


def update_lock(scenario_path: str | Path, reason: str) -> dict[str, str]:
    """Record (or deliberately change) a baseline hash. A reason is mandatory."""
    if not reason.strip():
        raise ValueError("update_lock requires a non-empty reason")
    from .context import parse_spec  # local import to avoid cycle
    sp = Path(scenario_path).resolve()
    spec = parse_spec(sp)
    files = _lock_files(sp, spec.context_source)
    lock = _read_lock()
    entry = lock["entries"].setdefault(spec.scenario_id, {"files": {}, "history": []})
    prev = check_lock_entry(spec.scenario_id, entry) if entry["history"] else GENESIS
    item = {"ts": datetime.now(timezone.utc).isoformat(), "reason": reason, "files": files, "prev": prev}
    item["entry_hash"] = _entry_hash(item)
    entry["files"] = files
    entry["history"].append(item)
    LOCK_PATH.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return files


def verify_files_against_lock(scenario_id: str, current: dict[str, str]) -> str:
    """Compare already-computed file hashes with the lock. Returns the lock head hash."""
    entry = _read_lock()["entries"].get(scenario_id)
    if entry is None:
        raise BaselineModifiedError(f"{scenario_id}: no baseline lock entry; run update_lock with a reason")
    head = check_lock_entry(scenario_id, entry)
    if current != entry["files"]:
        changed = sorted(k for k in set(current) | set(entry["files"]) if current.get(k) != entry["files"].get(k))
        raise BaselineModifiedError(f"{scenario_id}: baseline files changed since lock: {changed}")
    return head


def has_lock_entry(scenario_id: str) -> bool:
    return scenario_id in _read_lock()["entries"]


def verify_lock(scenario_path: str | Path) -> str:
    from .context import parse_spec
    sp = Path(scenario_path).resolve()
    spec = parse_spec(sp)
    return verify_files_against_lock(spec.scenario_id, _lock_files(sp, spec.context_source))
