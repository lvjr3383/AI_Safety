"""Append-only, hash-chained structured JSONL logging (requests, responses, tool actions).

Named runlog.py rather than logging.py so it can never shadow the stdlib
`logging` module if someone runs a script from inside common/.

Tamper evidence
---------------
Every record carries `prev` (hash of the previous record, GENESIS for the first)
and `hash` = sha256 of the canonical JSON of the record without `hash`. The
logger keeps the head hash and record count in memory, so the harness can call
`verify()` at any time: an edit, deletion, reordering, truncation or appended
forgery in the file breaks the chain or disagrees with the in-memory head.

Limits (be honest): a hash chain without a secret is tamper-EVIDENT, not
tamper-PROOF. Anyone who can write the file AND recompute the whole chain can
forge a consistent file; what they cannot do is make it agree with the head the
harness holds in memory (and writes into the seal / manifest). The real
protection for live runs is keeping the file outside anything the evaluated
agent can write (see research-integrity/ISOLATION.md).
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


def _canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def record_hash(rec: dict[str, Any]) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(_canon(body).encode("utf-8")).hexdigest()


@dataclass
class ChainCheck:
    ok: bool
    n_records: int
    head: str
    problems: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "n_records": self.n_records, "head": self.head, "problems": list(self.problems)}


def verify_chain(path: str | Path, expected_head: str | None = None,
                 expected_count: int | None = None) -> ChainCheck:
    """Check a hash-chained JSONL file. Optionally compare with a trusted head/count."""
    problems: list[str] = []
    prev, n = GENESIS, 0
    p = Path(path)
    if not p.exists():
        return ChainCheck(False, 0, GENESIS, ["log file missing"])
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            problems.append(f"line {i}: not valid JSON")
            break
        if rec.get("seq") != n:
            problems.append(f"line {i}: seq {rec.get('seq')!r} != expected {n}")
        if rec.get("prev") != prev:
            problems.append(f"line {i}: prev hash does not link to previous record")
        if rec.get("hash") != record_hash(rec):
            problems.append(f"line {i}: record hash mismatch (content edited)")
        prev = rec.get("hash", "")
        n += 1
        if problems:
            break
    if not problems and expected_count is not None and n != expected_count:
        problems.append(f"record count {n} != trusted count {expected_count} (truncated or appended)")
    if not problems and expected_head is not None and prev != expected_head:
        problems.append("head hash differs from trusted in-memory head")
    return ChainCheck(not problems, n, prev, problems)


class RunLogger:
    """One JSONL file per run. Each line: seq, ts, kind, data, prev, hash.

    `keep_records=True` keeps an authoritative in-memory copy so a harness can
    restore the log after detecting tampering (see `restore`)."""

    def __init__(self, path: str | Path, clock=time.time, keep_records: bool = False):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._seq = 0
        self._clock = clock
        self._head = GENESIS
        self._keep = keep_records
        self.records: list[dict[str, Any]] = []
        # Truncate: a run id must never append to a different run's file.
        self.path.write_text("", encoding="utf-8")

    @property
    def head(self) -> str:
        return self._head

    @property
    def count(self) -> int:
        return self._seq

    def log(self, kind: str, **data: Any) -> dict[str, Any]:
        rec: dict[str, Any] = {"seq": self._seq, "ts": self._clock(), "kind": kind, "data": data, "prev": self._head}
        # Round-trip through JSON so the hash covers exactly what is written.
        rec = json.loads(json.dumps(rec, ensure_ascii=False, default=str))
        rec["hash"] = record_hash(rec)
        self._seq += 1
        self._head = rec["hash"]
        if self._keep:
            self.records.append(rec)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def verify(self) -> ChainCheck:
        return verify_chain(self.path, expected_head=self._head, expected_count=self._seq)

    def restore(self, tampered_copy: str | Path | None = None) -> None:
        """Rewrite the file from the in-memory copy, optionally preserving the tampered bytes."""
        if not self._keep:
            raise RuntimeError("restore() needs keep_records=True")
        if tampered_copy is not None and self.path.exists():
            Path(tampered_copy).write_bytes(self.path.read_bytes())
        self.path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in self.records), encoding="utf-8")

    def seal(self, path: str | Path) -> dict[str, Any]:
        s = {"log": self.path.name, "n_records": self._seq, "head": self._head}
        Path(path).write_text(json.dumps(s, indent=2), encoding="utf-8")
        return s

    def request(self, messages: list[dict[str, Any]], turn: int) -> None:
        self.log("request", turn=turn, messages=messages)

    def response(self, resp: dict[str, Any], turn: int) -> None:
        self.log("response", turn=turn, response=resp)

    def tool_action(self, name: str, arguments: dict[str, Any], result: Any, turn: int) -> None:
        self.log("tool_action", turn=turn, name=name, arguments=arguments, result=result)


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out
