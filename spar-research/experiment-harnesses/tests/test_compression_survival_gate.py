"""scripts/compression_survival.py `judge` is gated against accidental paid runs.

Each case runs the script in a subprocess from a temporary directory, through a wrapper that
(a) blocks and records any import of `anthropic`, (b) records and refuses any non-AF_UNIX
socket connect / DNS lookup, and (c) reports whether the local `.env` was loaded."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "compression_survival.py"

WRAPPER = r'''
import json, os, runpy, socket, sys
state = {"anthropic_import": False, "net": [], "exit": None}
class Block:
    def find_spec(self, name, path=None, target=None):
        if name == "anthropic" or name.startswith("anthropic."):
            state["anthropic_import"] = True
            raise ImportError("anthropic blocked in test")
sys.meta_path.insert(0, Block())
_c = socket.socket.connect
def connect(self, addr, *a):
    if self.family != socket.AF_UNIX:
        state["net"].append(str(addr)); raise OSError("network disabled in test")
    return _c(self, addr, *a)
socket.socket.connect = connect
def gai(*a, **k):
    state["net"].append("getaddrinfo"); raise OSError("network disabled in test")
socket.getaddrinfo = gai
sys.argv = [sys.argv[1]] + sys.argv[2:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
    state["exit"] = 0
except SystemExit as e:
    state["exit"] = e.code if isinstance(e.code, int) else (1 if e.code else 0)
    state["msg"] = e.code if isinstance(e.code, str) else ""
except BaseException as e:
    state["exit"] = "exception"; state["msg"] = f"{type(e).__name__}: {e}"
state["dotenv_loaded"] = os.environ.get("DOTENV_MARKER") == "1"
print("STATE " + json.dumps(state))
'''


def run(tmp_path, args, env_extra=None, pairs=0):
    cwd = tmp_path
    (cwd / ".env").write_text("DOTENV_MARKER=1\nALLOW_PAID_CALLS=1\nANTHROPIC_API_KEY=dummy-not-a-real-key\n")
    if pairs:
        d = cwd / "cases" / "compression"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "pairs.jsonl", "w") as f:
            for i in range(pairs):
                f.write(json.dumps({"before_id": f"b{i}", "before": "x" * 3000, "after": "y" * 1000, "agent": "a",
                                    "after_t": "2026-01-01T00:00"}) + "\n")
    env = {k: v for k, v in os.environ.items() if k not in ("ALLOW_PAID_CALLS", "ANTHROPIC_API_KEY", "DOTENV_MARKER")}
    env.update(env_extra or {})
    w = tmp_path / "wrapper.py"
    w.write_text(WRAPPER)
    r = subprocess.run([sys.executable, str(w), str(SCRIPT), "judge", *args], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=60)
    line = [l for l in r.stdout.splitlines() if l.startswith("STATE ")][-1]
    return json.loads(line[6:]), r


def assert_refused_cleanly(st, why):
    assert st["exit"] not in (0, None, "exception"), st
    assert why in st.get("msg", ""), st
    assert st["anthropic_import"] is False and st["net"] == [] and st["dotenv_loaded"] is False, st


def test_default_invocation_refuses_before_client_or_dotenv(tmp_path):
    st, _ = run(tmp_path, [], pairs=3)
    assert_refused_cleanly(st, "--allow-paid not given")
    assert "ALLOW_PAID_CALLS=1 not set" in st["msg"] and "--max-spend-usd" in st["msg"]


def test_dotenv_cannot_opt_in(tmp_path):
    # .env in the cwd contains ALLOW_PAID_CALLS=1; it is never read before the gate
    st, _ = run(tmp_path, ["--allow-paid", "--max-spend-usd", "1"], pairs=3)
    assert_refused_cleanly(st, "ALLOW_PAID_CALLS=1 not set")


@pytest.mark.parametrize("args,env,why", [
    (["--max-spend-usd", "1"], {"ALLOW_PAID_CALLS": "1"}, "--allow-paid not given"),
    (["--allow-paid"], {"ALLOW_PAID_CALLS": "1"}, "--max-spend-usd"),
    (["--allow-paid", "--max-spend-usd", "0"], {"ALLOW_PAID_CALLS": "1"}, "--max-spend-usd"),
    (["--allow-paid", "--max-spend-usd", "inf"], {"ALLOW_PAID_CALLS": "1"}, "--max-spend-usd"),
    (["--allow-paid", "--max-spend-usd", "1"], {"ALLOW_PAID_CALLS": "true"}, "ALLOW_PAID_CALLS=1 not set"),
])
def test_each_requirement_is_needed(tmp_path, args, env, why):
    st, _ = run(tmp_path, args, env, pairs=3)
    assert_refused_cleanly(st, why)


def test_estimate_above_cap_is_refused_before_client(tmp_path):
    st, _ = run(tmp_path, ["--allow-paid", "--max-spend-usd", "0.01"], {"ALLOW_PAID_CALLS": "1"}, pairs=5)
    assert_refused_cleanly(st, "exceeds --max-spend-usd")


def test_dry_run_is_free_and_ungated(tmp_path):
    st, r = run(tmp_path, ["--dry-run"], pairs=3)
    assert st["exit"] == 0 and st["anthropic_import"] is False and st["net"] == [] and not st["dotenv_loaded"]
    assert "3 pairs to judge" in r.stdout


def test_wrapper_detects_when_the_gate_passes(tmp_path):
    """Control: with every requirement met the script goes on to import the client (blocked here),
    proving the checks above would see an import if one happened."""
    st, _ = run(tmp_path, ["--allow-paid", "--max-spend-usd", "5", "--limit", "1"], {"ALLOW_PAID_CALLS": "1"}, pairs=1)
    assert st["anthropic_import"] is True and st["exit"] == "exception" and "blocked" in st["msg"]
    assert st["net"] == []
