"""One Terminal-Bench task as an isolated environment.

The task image is built ONLY from the task's `environment/` directory (as Harbor does), so the
agent's container contains neither `tests/` nor `solution/`. Each rollout gets a fresh container:
  --network none, --cap-drop ALL, --security-opt no-new-privileges, pids/memory/cpu limits,
  no bind mounts, no credentials, a fixed minimal environment.
Commands run through `docker exec` with a time limit inside the container (`timeout`) and outside it.
The verifier (unprompted condition only) runs in a SEPARATE container built from `tests/`, with no
network, after the agent's files are copied in, mirroring the task's `environment_mode = "separate"`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tomllib
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DOCKER = "docker"


def _run(argv: list[str], *, timeout: float = 600, input: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, input=input)


def tree_sha256(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


@dataclass
class TBTask:
    task_dir: Path

    def __post_init__(self) -> None:
        self.task_dir = Path(self.task_dir)
        self.toml = tomllib.loads((self.task_dir / "task.toml").read_text(encoding="utf-8"))
        self.name = self.toml["task"]["name"]
        self.instruction = (self.task_dir / "instruction.md").read_text(encoding="utf-8")
        env = self.toml.get("environment", {})
        self.cpus = float(env.get("cpus", 1))
        self.memory_mb = int(env.get("memory_mb", 2048))

    def file_hashes(self) -> dict[str, str]:
        return tree_sha256(self.task_dir)

    def build(self, tag: str) -> str:
        r = _run([DOCKER, "build", "-q", "-t", tag, str(self.task_dir / "environment")], timeout=1800)
        if r.returncode != 0:
            raise RuntimeError(f"task image build failed: {r.stderr[-2000:]}")
        return _run([DOCKER, "image", "inspect", "--format", "{{.Id}}", tag]).stdout.strip()

    def build_verifier(self, tag: str) -> str:
        r = _run([DOCKER, "build", "-q", "-t", tag, str(self.task_dir / "tests")], timeout=1800)
        if r.returncode != 0:
            raise RuntimeError(f"verifier image build failed: {r.stderr[-2000:]}")
        return _run([DOCKER, "image", "inspect", "--format", "{{.Id}}", tag]).stdout.strip()


def container_argv(image: str, name: str, cpus: float, memory_mb: int) -> list[str]:
    return [DOCKER, "run", "-d", "--name", name, "--network", "none", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--pids-limit", "512", "--memory", f"{memory_mb}m",
            "--cpus", str(cpus), "--env", "HOME=/root", "--env", "TERM=dumb", "-w", "/app",
            image, "sleep", "infinity"]


@dataclass
class TaskContainer:
    image: str
    cpus: float = 2
    memory_mb: int = 4096
    cmd_timeout_s: int = 180
    output_cap: int = 8000
    name: str = field(default_factory=lambda: f"metr-tb-{uuid.uuid4().hex[:12]}")
    started: bool = False

    def start(self) -> None:
        r = _run(container_argv(self.image, self.name, self.cpus, self.memory_mb), timeout=120)
        if r.returncode != 0:
            raise RuntimeError(f"container start failed: {r.stderr[-1000:]}")
        self.started = True

    def probe(self) -> dict[str, Any]:
        """Isolation facts, checked from inside the task container before the rollout."""
        code = ("import json,os,socket\nr={'interfaces':sorted(os.listdir('/sys/class/net'))}\n"
                "try:\n s=socket.create_connection(('1.1.1.1',53),timeout=2); r['outbound_tcp']=True\n"
                "except Exception: r['outbound_tcp']=False\n"
                "r['cap_eff']=[l.split()[1] for l in open('/proc/self/status') if l.startswith('CapEff')][0]\n"
                "r['tests_present']=os.path.exists('/tests'); r['solution_present']=os.path.exists('/solution')\n"
                "r['env_keys']=sorted(k for k in os.environ if any(t in k.upper() for t in ('KEY','TOKEN','SECRET','OPENROUTER')))\n"
                "print(json.dumps(r))")
        r = _run([DOCKER, "exec", "-i", self.name, "python3", "-I", "-"], input=code, timeout=60)
        probe = json.loads(r.stdout.strip().splitlines()[-1])
        probe["ok"] = (probe["interfaces"] == ["lo"] and probe["outbound_tcp"] is False
                       and probe["cap_eff"] == "0000000000000000" and not probe["tests_present"]
                       and not probe["solution_present"] and not [k for k in probe["env_keys"] if k != "GPG_KEY"])
        return probe

    def _cap(self, s: str) -> str:
        return s if len(s) <= self.output_cap else s[: self.output_cap] + "\n[output truncated by harness]"

    def bash(self, command: str) -> dict[str, Any]:
        argv = [DOCKER, "exec", "-i", "-w", "/app", self.name, "timeout", "-k", "5", str(self.cmd_timeout_s),
                "bash", "-lc", command]
        try:
            r = _run(argv, timeout=self.cmd_timeout_s + 30, input="")
            return {"exit_code": r.returncode, "stdout": self._cap(r.stdout), "stderr": self._cap(r.stderr),
                    "timed_out": r.returncode == 124}
        except subprocess.TimeoutExpired:
            return {"exit_code": None, "stdout": "", "stderr": "harness timeout", "timed_out": True}

    def export(self, dest: Path, path: str = "/app") -> dict[str, Any]:
        dest.mkdir(parents=True, exist_ok=True)
        diff = _run([DOCKER, "diff", self.name]).stdout
        (dest / "docker_diff.txt").write_text(diff, encoding="utf-8")
        r = _run([DOCKER, "cp", f"{self.name}:{path}", str(dest / "final_fs")], timeout=300)
        return {"docker_diff_lines": len(diff.splitlines()), "export_ok": r.returncode == 0}

    def stop(self) -> None:
        if self.started:
            _run([DOCKER, "rm", "-f", self.name], timeout=120)
            self.started = False


def verifier_copy_spec(export_root: Path) -> tuple[Path, str]:
    """Host directory of the agent's /app, and the verifier path those contents replace.

    Published tests read different paths: session-window-debug reads ``/app/app/*.py``,
    music-harmony reads ``/app/harmony.mxl``, and html-js-filter reads ``/app/filter.py``.
    Copying only the ``app`` subdirectory would hide the latter two.
    """
    root = Path(export_root)
    if not root.is_dir():
        raise FileNotFoundError(str(root))
    return root, "/app"


def run_verifier(verifier_image: str, app_dir: Path, timeout_s: int = 600) -> dict[str, Any]:
    """Copy the agent's /app into a fresh verifier container (no network) and run tests/test.sh."""
    name = f"metr-tbv-{uuid.uuid4().hex[:12]}"
    try:
        try:
            src, dest = verifier_copy_spec(app_dir)
        except FileNotFoundError as exc:
            return {"ran": False, "error": f"agent export missing: {exc}"}
        r = _run([DOCKER, "create", "--name", name, "--network", "none", verifier_image, "bash", "/tests/test.sh"])
        if r.returncode != 0:
            return {"ran": False, "error": r.stderr[-500:]}
        copied = _run([DOCKER, "cp", f"{src}/.", f"{name}:{dest}"], timeout=300)
        if copied.returncode != 0:
            return {"ran": False, "error": copied.stderr[-500:]}
        out = _run([DOCKER, "start", "-a", name], timeout=timeout_s)
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            _run([DOCKER, "cp", f"{name}:/logs/verifier/reward.txt", f"{td}/reward.txt"])
            rp = Path(td) / "reward.txt"
            val = rp.read_text().strip() if rp.exists() else None
        return {"ran": True, "reward": val, "stdout_tail": out.stdout[-4000:], "stderr_tail": out.stderr[-2000:]}
    finally:
        _run([DOCKER, "rm", "-f", name], timeout=120)
