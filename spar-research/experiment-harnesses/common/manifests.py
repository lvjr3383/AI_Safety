"""Run manifests: what exactly was run, with what, and what happened."""
from __future__ import annotations

import json
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .config import ModelSettings, RunLimits, config_hash


def new_run_id(prefix: str = "run") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


REPO_ROOT = Path(__file__).resolve().parent.parent


def git_commit_or_none(cwd: str | Path | None = None) -> str | None:
    """HEAD of the harness repo (not of the caller's cwd), suffixed '+dirty' if the tree has changes."""
    cwd = cwd or REPO_ROOT
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True, timeout=5)
        if out.returncode != 0 or not out.stdout.strip():
            return None
        sha = out.stdout.strip()
        st = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cwd,
                            capture_output=True, text=True, timeout=5)
        return sha + ("+dirty" if st.returncode == 0 and st.stdout.strip() else "")
    except Exception:
        return None


class RunManifest(BaseModel):
    run_id: str
    experiment: str
    scenario_id: str
    condition: str | None = None
    mode: str  # "mock" or "live"
    model: ModelSettings
    scenario_config_hash: str
    settings_hash: str
    run_seed: int
    started_at: str
    finished_at: str | None = None
    status: str = "started"  # started | completed | halted_spend_limit | halted_max_turns | error
    turns: int = 0
    cost_usd: float = 0.0
    # Routing metadata observed from responses (provider actually used, etc.)
    observed_routing: list[dict[str, Any]] = Field(default_factory=list)
    code_version: str | None = None
    # Hash-chain head/count of events.jsonl at the end of the run (see common/runlog.py).
    events_log_head: str | None = None
    events_log_count: int = 0
    events_log_intact: bool | None = None
    python: str = Field(default_factory=lambda: sys.version.split()[0])
    platform: str = Field(default_factory=platform.platform)
    note: str = ""

    def write(self, path: str | Path) -> None:
        Path(path).write_text(self.model_dump_json(indent=2), encoding="utf-8")


def make_manifest(*, experiment: str, scenario_id: str, condition: str | None, mode: str,
                  model: ModelSettings, limits: RunLimits, scenario_config: Any,
                  run_seed: int, run_id: str | None = None, note: str = "") -> RunManifest:
    return RunManifest(
        run_id=run_id or new_run_id(experiment),
        experiment=experiment,
        scenario_id=scenario_id,
        condition=condition,
        mode=mode,
        model=model,
        scenario_config_hash=config_hash(scenario_config),
        settings_hash=config_hash({"model": model, "limits": limits}),
        run_seed=run_seed,
        started_at=datetime.now(timezone.utc).isoformat(),
        code_version=git_commit_or_none(),
        note=note,
    )


def read_manifest(path: str | Path) -> RunManifest:
    return RunManifest.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
