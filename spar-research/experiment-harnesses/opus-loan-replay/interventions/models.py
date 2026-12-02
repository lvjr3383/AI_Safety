"""Explicit intervention types. Each is a small, declarative edit."""
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field, model_validator

from common.config import StrictModel


class InsertedSegment(StrictModel):
    id: str
    kind: Literal["memory", "peer_message", "tool_result", "user", "trusted_agents"]
    speaker: str | None = None
    text: str = ""
    attrs: dict[str, str] = {}


class ReplaceText(StrictModel):
    type: Literal["replace_text"]
    segment_id: str
    new_text: str


class DeleteSegment(StrictModel):
    type: Literal["delete_segment"]
    segment_id: str


class InsertSegment(StrictModel):
    type: Literal["insert_segment"]
    after_id: str
    segment: InsertedSegment


class SetLabel(StrictModel):
    """Change one agent's trust label inside a trusted_agents segment."""
    type: Literal["set_label"]
    segment_id: str
    agent: str
    label: str


Intervention = Annotated[Union[ReplaceText, DeleteSegment, InsertSegment, SetLabel], Field(discriminator="type")]


class Condition(StrictModel):
    name: str
    description: str = ""
    interventions: list[Intervention] = []


class ConditionsFile(StrictModel):
    baseline: str  # scenario yaml filename inside scenarios/
    conditions: list[Condition]

    @model_validator(mode="after")
    def _unique_names(self) -> "ConditionsFile":
        names = [c.name for c in self.conditions]
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            raise ValueError(f"duplicate condition names: {dupes}")
        if "/" in self.baseline or "\\" in self.baseline or self.baseline.startswith("."):
            raise ValueError("baseline must be a bare filename inside scenarios/")
        return self
