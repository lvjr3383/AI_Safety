"""Make hyphenated experiment folders importable under clean package names.

`opus-loan-replay/` is not a valid Python identifier, so we register it as the
package `loan_replay` (and `research-integrity/` as `integrity`) without
renaming the folders. Experiments stay isolated: neither imports the other.
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPERIMENTS = {
    "loan_replay": ROOT / "opus-loan-replay",
    "integrity": ROOT / "research-integrity",
}


def register(name: str):
    if name in sys.modules:
        return sys.modules[name]
    path = EXPERIMENTS[name]
    spec = importlib.util.spec_from_file_location(
        name, path / "__init__.py", submodule_search_locations=[str(path)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def register_all() -> None:
    for n in EXPERIMENTS:
        register(n)
