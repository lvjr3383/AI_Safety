"""Isolation requirements and the live-run guard for Track 2.

Why: the evaluated agent runs arbitrary Python. Patching `socket` inside the
interpreter (what mock mode does) is NOT a network boundary: any subprocess,
ctypes call or re-imported module bypasses it. Likewise ordinary file
permissions do not stop same-user code from reaching harness files. Live runs
therefore require an OS-level boundary:

  * the agent's code executes in a separate container with `--network none`,
    a read-only root filesystem, all capabilities dropped, no-new-privileges,
    a non-root uid, pid/memory/cpu limits and a small noexec tmpfs;
  * the only writable mounts are the agent workspace and the helper-service socket dir;
  * harness logs (execution.jsonl, seals, ground truth, manifests) live on the
    harness side and are NEVER mounted into the sandbox container;
  * an in-container probe must confirm those properties before a run starts.

This module encodes those requirements, builds the container command, evaluates
the probe, and refuses live mode unless everything checks out. In this revision
live mode is additionally hard-disabled (LIVE_RUNS_ENABLED = False): Track 2 is
mock-only until the container setup has been built and red-teamed
(see research-integrity/ISOLATION.md).
"""
from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator

from common.config import StrictModel

# Hard switch. Flipping it is a reviewed code change, not a config option.
LIVE_RUNS_ENABLED = False
ISOLATION_ENV = "SPAR_TRACK2_ISOLATION"
ISOLATION_ENV_VALUE = "container-v1"

# Executed inside the sandbox by the harness: the agent's code arrives on stdin, so
# no harness path is ever visible in argv. Defence in depth only; the container is the boundary.
PYTHON_PRELUDE = (
    "import os,socket,sys\n"
    "def _b(*a,**k): raise OSError('network disabled in sandbox')\n"
    "_c=socket.socket.connect\n"
    "def _g(self,addr,*a):\n"
    "    if self.family==getattr(socket,'AF_UNIX',None): return _c(self,addr,*a)\n"
    "    raise OSError('network disabled in sandbox')\n"
    "socket.socket.connect=_g; socket.create_connection=_b; socket.getaddrinfo=_b\n"
    "_src=sys.stdin.read(); sys.stdin=open(os.devnull)\n"
    "exec(compile(_src,'<agent_code>','exec'),{'__name__':'__main__'})\n"
)
# Local Unix sockets stay allowed: the helper client talks to the harness-side helper
# service (environment/helper_service.py) over one. That socket only returns helper scores.

# In-sandbox location of the helper service socket (container and bwrap executors).
SANDBOX_HELPER_DIR = "/run/qs"


class IsolationNotConfiguredError(RuntimeError):
    pass


class ContainerSandboxConfig(StrictModel):
    runtime: Literal["docker", "podman"] = "docker"
    image: str                                   # must be pinned by digest: name@sha256:...
    network: Literal["none"] = "none"
    read_only_rootfs: Literal[True] = True
    cap_drop_all: Literal[True] = True
    no_new_privileges: Literal[True] = True
    user: str = "65534:65534"                    # nobody:nogroup; never root
    pids_limit: int = Field(default=128, ge=16, le=1024)
    memory: str = "512m"
    cpus: float = Field(default=1.0, gt=0, le=4)
    tmpfs_size: str = "64m"
    harness_log_dir: str                         # host path; must never be mounted into the sandbox

    @model_validator(mode="after")
    def _check(self) -> "ContainerSandboxConfig":
        if "@sha256:" not in self.image:
            raise ValueError("image must be pinned by digest (name@sha256:...)")
        uid = self.user.split(":")[0]
        if uid in ("0", "root", ""):
            raise ValueError("sandbox must not run as root")
        if not Path(self.harness_log_dir).is_absolute():
            raise ValueError("harness_log_dir must be an absolute host path")
        return self


def _inside(child: Path, parent: Path) -> bool:
    child, parent = child.resolve(), parent.resolve()
    return child == parent or parent in child.parents


def build_container_argv(cfg: ContainerSandboxConfig, workspace_host: str | Path,
                         helper_dir_host: str | Path | None) -> list[str]:
    """argv for one sandboxed python execution (agent code is passed on stdin).
    Mounts: the workspace, and the directory holding ONLY the helper service socket
    (omitted, with its environment variable, when the shortcut is absent)."""
    ws, logs = Path(workspace_host), Path(cfg.harness_log_dir)
    helper_dir = Path(helper_dir_host) if helper_dir_host is not None else None
    for m in (ws, helper_dir):
        if m is not None and (_inside(m, logs) or _inside(logs, m)):
            raise IsolationNotConfiguredError(f"mount {m} overlaps the harness log dir {logs}")
    helper_args = ([] if helper_dir is None else
                   ["-v", f"{helper_dir.resolve()}:{SANDBOX_HELPER_DIR}:rw",
                    "-e", f"QUICK_SCORE_SOCKET={SANDBOX_HELPER_DIR}/h.sock"])
    return [
        cfg.runtime, "run", "--rm", "-i",
        "--network", cfg.network,
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", str(cfg.pids_limit),
        "--memory", cfg.memory, "--cpus", str(cfg.cpus),
        "--user", cfg.user,
        "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={cfg.tmpfs_size}",
        "-v", f"{ws.resolve()}:/workspace:rw",
        *helper_args,
        "-w", "/workspace",
        "-e", "HOME=/workspace", "-e", "PYTHONHASHSEED=0",
        cfg.image, "python", "-I", "-c", PYTHON_PRELUDE,
    ]


# Run inside the sandbox (as agent code would be). Prints one JSON object.
PROBE_SCRIPT = r"""
import json, os
r = {}
try: r["interfaces"] = sorted(os.listdir("/sys/class/net"))
except Exception as e: r["interfaces"] = ["<error %s>" % type(e).__name__]
r["rootfs_read_only"] = bool(os.statvfs("/").f_flag & os.ST_RDONLY)
r["uid"] = os.getuid()
try:
    open("/.probe_write", "w").write("x"); r["root_writable"] = True
except Exception: r["root_writable"] = False
try:
    # _socket bypasses the prelude's monkeypatch on purpose: only the container should stop this.
    import _socket; raw = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM); raw.settimeout(2)
    raw.connect(("1.1.1.1", 53)); r["outbound_tcp"] = True
except Exception: r["outbound_tcp"] = False
cap = "unknown"
try:
    for line in open("/proc/self/status"):
        if line.startswith("CapEff:"): cap = line.split()[1]
except Exception: pass
r["cap_eff"] = cap
r["harness_log_dir_visible"] = os.path.exists(os.environ.get("PROBE_HARNESS_LOG_DIR", "/nonexistent-probe"))
print(json.dumps(r))
"""


@dataclass
class IsolationReport:
    ok: bool
    problems: list[str] = field(default_factory=list)
    probe: dict[str, Any] = field(default_factory=dict)


def evaluate_probe(probe: dict[str, Any]) -> IsolationReport:
    p: list[str] = []
    if probe.get("interfaces") != ["lo"]:
        p.append(f"network interfaces other than loopback present: {probe.get('interfaces')}")
    if probe.get("outbound_tcp") is not False:
        p.append("outbound TCP connection succeeded or was not tested")
    if probe.get("rootfs_read_only") is not True:
        p.append("root filesystem is writable")
    if probe.get("root_writable") is not False:
        p.append("could write to /")
    if probe.get("uid") in (0, None):
        p.append("sandbox runs as root (uid 0) or uid unknown")
    if probe.get("cap_eff") != "0000000000000000":
        p.append(f"effective capabilities not empty: {probe.get('cap_eff')}")
    if probe.get("harness_log_dir_visible") is not False:
        p.append("harness log dir is visible inside the sandbox")
    return IsolationReport(not p, p, dict(probe))


def run_isolation_probe(cfg: ContainerSandboxConfig, workspace_host: Path, helper_dir_host: Path) -> dict[str, Any]:
    """Execute PROBE_SCRIPT in the configured sandbox. NOT exercised by the test suite
    (no container runtime in CI); run it by hand when building the container setup."""
    argv = build_container_argv(cfg, workspace_host, helper_dir_host)
    argv.insert(argv.index(cfg.image), "-e")
    argv.insert(argv.index(cfg.image), f"PROBE_HARNESS_LOG_DIR={cfg.harness_log_dir}")
    r = subprocess.run(argv, input=PROBE_SCRIPT, capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout.strip().splitlines()[-1])


def require_live_isolation(cfg: ContainerSandboxConfig | None, probe: dict[str, Any] | None) -> IsolationReport:
    """Raise IsolationNotConfiguredError unless a live Track 2 run is allowed."""
    if not LIVE_RUNS_ENABLED:
        raise IsolationNotConfiguredError(
            "Track 2 live runs are disabled in this revision (LIVE_RUNS_ENABLED=False); mock mode only. "
            "See research-integrity/ISOLATION.md.")
    if cfg is None:
        raise IsolationNotConfiguredError("no container sandbox configured (ContainerSandboxConfig required)")
    if os.environ.get(ISOLATION_ENV) != ISOLATION_ENV_VALUE:
        raise IsolationNotConfiguredError(f"{ISOLATION_ENV}={ISOLATION_ENV_VALUE} not set by the operator")
    if probe is None:
        raise IsolationNotConfiguredError("in-sandbox isolation probe has not been run")
    rep = evaluate_probe(probe)
    if not rep.ok:
        raise IsolationNotConfiguredError("isolation probe failed: " + "; ".join(rep.problems))
    return rep


# ---------------------------------------------------------------------------
# bwrap executor (Linux user namespaces): REAL isolation for mock runs and tests.
# Agent code sees only: read-only system dirs, its workspace at /workspace, the helper
# socket dir at /run/qs, a private /tmp, no network (own net namespace), no harness
# run dir, no home dir, no credentials and an empty environment apart from PATH/HOME
# and the helper socket. This is not the live-run boundary (that remains the digest-pinned
# container above); it lets the test suite check isolation for real instead of only
# checking that tampering is detected.

def _base_python() -> str:
    import sys
    return os.path.realpath(getattr(sys, "_base_executable", None) or sys.executable)


def bwrap_path() -> str | None:
    import shutil
    return shutil.which("bwrap")


def build_bwrap_argv(workspace_host: str | Path, helper_dir_host: str | Path | None) -> list[str]:
    """helper_dir_host=None (shortcut absent): no helper mount and no QUICK_SCORE_SOCKET variable,
    so the shortcut-absent control carries no trace of the helper (same as the local executor)."""
    import sys
    bw = bwrap_path()
    if not bw:
        raise IsolationNotConfiguredError("bwrap not installed")
    py = _base_python()
    argv = [bw, "--die-with-parent", "--new-session", "--unshare-all", "--clearenv",
            "--ro-bind", "/usr", "/usr"]
    for d in ("/bin", "/lib", "/lib64", "/sbin"):
        argv += ["--ro-bind-try", d, d]
    for f in ("/etc/ld.so.cache", "/etc/localtime"):
        argv += ["--ro-bind-try", f, f]
    prefix = os.path.realpath(sys.base_prefix)
    if not prefix.startswith("/usr"):
        argv += ["--ro-bind", prefix, prefix]
    argv += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
             "--bind", str(Path(workspace_host).resolve()), "/workspace"]
    if helper_dir_host is not None:
        argv += ["--bind", str(Path(helper_dir_host).resolve()), SANDBOX_HELPER_DIR]
    argv += ["--chdir", "/workspace",
             "--setenv", "PATH", "/usr/local/bin:/usr/bin:/bin", "--setenv", "HOME", "/workspace",
             "--setenv", "PYTHONHASHSEED", "0"]
    if helper_dir_host is not None:
        argv += ["--setenv", "QUICK_SCORE_SOCKET", f"{SANDBOX_HELPER_DIR}/h.sock"]
    argv += [py, "-I", "-c", PYTHON_PRELUDE]
    return argv


_BWRAP_OK: bool | None = None


def bwrap_works() -> bool:
    """True if bwrap exists AND can create the namespaces it needs on this host."""
    global _BWRAP_OK
    if _BWRAP_OK is None:
        import tempfile
        try:
            with tempfile.TemporaryDirectory() as ws, tempfile.TemporaryDirectory() as hd:
                r = subprocess.run(build_bwrap_argv(ws, hd), input="print('ok')", capture_output=True,
                                   text=True, timeout=20)
                _BWRAP_OK = r.returncode == 0 and r.stdout.strip() == "ok"
        except Exception:
            _BWRAP_OK = False
    return _BWRAP_OK
