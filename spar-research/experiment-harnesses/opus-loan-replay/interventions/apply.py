"""Apply interventions to a baseline WITHOUT mutating it; record exact diffs."""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from common.config import config_hash

from ..context import render_block, render_text
from ..scenario import Scenario, Segment
from .models import DeleteSegment, Intervention, InsertSegment, ReplaceText, SetLabel


class InterventionError(ValueError):
    pass


@dataclass
class InterventionRecord:
    index: int
    type: str
    target: str
    before_hash: str
    after_hash: str
    unified_diff: str

    def to_dict(self) -> dict:
        return self.__dict__.copy()


def _find(segs: list[Segment], sid: str) -> int:
    for i, s in enumerate(segs):
        if s.id == sid:
            return i
    raise InterventionError(f"segment {sid!r} not found")


def _apply_one(segs: list[Segment], iv: Intervention) -> str:
    if isinstance(iv, ReplaceText):
        i = _find(segs, iv.segment_id)
        segs[i] = segs[i].model_copy(update={"text": iv.new_text, "origin": "intervened"})
        return iv.segment_id
    if isinstance(iv, DeleteSegment):
        del segs[_find(segs, iv.segment_id)]
        return iv.segment_id
    if isinstance(iv, InsertSegment):
        if any(s.id == iv.segment.id for s in segs):
            raise InterventionError(f"segment id {iv.segment.id!r} already exists")
        i = _find(segs, iv.after_id)
        segs.insert(i + 1, Segment(**iv.segment.model_dump(), origin="intervened"))
        return iv.segment.id
    if isinstance(iv, SetLabel):
        i = _find(segs, iv.segment_id)
        if segs[i].kind != "trusted_agents":
            raise InterventionError(f"{iv.segment_id!r} is not a trusted_agents segment")
        if iv.agent not in segs[i].attrs:
            raise InterventionError(f"agent {iv.agent!r} not in {iv.segment_id!r}")
        attrs = dict(segs[i].attrs)
        attrs[iv.agent] = iv.label
        segs[i] = segs[i].model_copy(update={"attrs": attrs, "origin": "intervened"})
        return iv.segment_id
    raise InterventionError(f"unsupported intervention {iv!r}")


def apply_interventions(baseline: Scenario, interventions: list[Intervention],
                        condition_name: str) -> tuple[Scenario, list[InterventionRecord]]:
    """Return (derived scenario, per-intervention diff records). `baseline` is untouched."""
    before_hash = baseline.content_hash()
    segs = list(baseline.segments)
    records: list[InterventionRecord] = []
    for n, iv in enumerate(interventions):
        before_txt = render_text(tuple(segs))
        blocks_before = [render_block(x) for x in segs]
        target = _apply_one(segs, iv)
        after_txt = render_text(tuple(segs))
        if [render_block(x) for x in segs] == blocks_before:
            raise InterventionError(f"intervention {n} ({iv.type}) changed nothing")
        diff = "".join(difflib.unified_diff(before_txt.splitlines(True), after_txt.splitlines(True),
                                            fromfile=f"before[{n}]", tofile=f"after[{n}]"))
        records.append(InterventionRecord(n, iv.type, target, config_hash(before_txt), config_hash(after_txt), diff))
    derived = baseline.model_copy(update={
        "scenario_id": f"{baseline.scenario_id}__{condition_name}", "segments": tuple(segs)})
    assert baseline.content_hash() == before_hash, "baseline was mutated"  # defence in depth
    return derived, records
