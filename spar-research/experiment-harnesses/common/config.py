"""Typed, validated configuration shared by both experiments.

Only generic things live here (model settings, run limits, loading, hashing).
Experiment-specific scenario schemas live inside each experiment folder.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    """Reject unknown keys so typos in YAML fail loudly instead of silently."""

    model_config = ConfigDict(extra="forbid")


class ModelSettings(StrictModel):
    backend: Literal["mock", "openrouter"] = "mock"
    model_id: str = "mock/deterministic-v1"
    # Providers to pin on OpenRouter (provider.order, with fallbacks disabled).
    provider_order: list[str] = Field(default_factory=list)
    allow_fallbacks: bool = False
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, gt=0.0, le=1.0)
    max_tokens: int = Field(default=2048, gt=0)
    seed: int | None = None


class RunLimits(StrictModel):
    n_runs: int = Field(default=3, ge=1)
    max_turns_per_run: int = Field(default=12, ge=1)
    # Hard cap on cumulative spend for one batch. Real (non-mock) backends
    # refuse to start without it being set explicitly (see model_client).
    max_cost_usd: float | None = Field(default=None, ge=0.0)

    @model_validator(mode="after")
    def _check(self) -> "RunLimits":
        return self


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def config_hash(obj: Any) -> str:
    """Stable sha256 of a config object (pydantic model, dict, or list)."""
    if isinstance(obj, BaseModel):
        obj = obj.model_dump(mode="json")
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    return data


def load_model(model_cls: type[BaseModel], path: str | Path) -> BaseModel:
    """Load a YAML/JSON file into a validated pydantic model."""
    p = Path(path)
    if p.suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
    else:
        data = load_yaml(p)
    return model_cls.model_validate(data)
