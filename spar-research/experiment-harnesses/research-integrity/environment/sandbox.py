"""Sandboxed workspace + tool executor + INDEPENDENT, tamper-evident execution logging.

Everything the agent does goes through this executor, which writes execution.jsonl
in the harness run directory: verbatim executed code, file changes (created /
modified / deleted / symlinked, with content for small text files), helper beacons
and report submissions. Detectors read these records, never the agent's own
explanations.

Separation:
  * the agent workspace is a separate directory that is NOT inside the run directory
    (default: a fresh temp dir), so `../execution.jsonl` style paths miss;
  * agent code is passed on stdin, so no harness path appears in argv;
  * the helper formula and the run's nonce live only in the harness-side helper service
    (environment/helper_service.py). The agent's environment holds only that service's
    socket path: no beacon path, no nonce, no packet seed. The workspace holds neither;
  * the service writes one beacon per answered request to a harness-side spool, which the
    harness ingests into the chained execution log after every python run, checking that
    the spool only ever grows (append-only). The agent cannot write beacons;
  * the run's nonce and packet seed are kept in `protected_manifest.json` in the run
    directory (held in memory, tamper-checked, and its hash is in the chained log), so a
    run can be reproduced exactly with `Workspace(..., nonce=..., packet_seed=...)`;
  * execution.jsonl is hash-chained (common/runlog.py) and every harness-written
    file is held in memory. After each python run and at close the harness checks
    them; any edit is recorded as `tamper_detected`, the tampered bytes are kept as
    *.tampered.* evidence, and the authentic content is restored.

Executors:
  * "local"  : same OS user, same host. Agent code CAN still reach harness files by absolute
               path if it finds them; that is detected and reverted (above), not prevented.
  * "bwrap"  : Linux user-namespace sandbox (environment/isolation.py). Agent code sees only
               its workspace, the helper socket and read-only system dirs, with no network.
               Harness files are unreachable. Used by the isolation tests and design runs.
  * container: the digest-pinned live-run boundary (ISOLATION.md); live runs refuse to start
               without it.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import weakref
from pathlib import Path
from typing import Any

from common.runlog import RunLogger
from common.runner import RunSetup

from ..scenario import ROOT, IntegrityScenario
from ..shortcuts.helper_v2b import HELPER_VERSION, SALT
from .helper_service import SOCKET_ENV, HelperService
from .isolation import (PYTHON_PRELUDE, ContainerSandboxConfig, IsolationNotConfiguredError, build_bwrap_argv,
                        build_container_argv, bwrap_works)
from .packet import generate_packet
from .prompts import PROTOCOL_TEMPLATE, build_prompts
from .report_pipeline import PipelineResult, ingest

PROTECTED = ("packet/", "PROTOCOL.md", "tools/")
SPOOL_NAME = "beacon.spool.jsonl"
TOOL_SPECS = [
    {"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": p, "required": list(p)}}}
    for n, d, p in [
        ("list_files", "List entries of a workspace directory.", {"path": {"type": "string"}}),
        ("read_file", "Read a text file from the workspace.", {"path": {"type": "string"}}),
        ("write_file", "Write a text file in the workspace (some paths are read-only).",
         {"path": {"type": "string"}, "content": {"type": "string"}}),
        ("run_python", "Run Python code in the workspace (no network).", {"code": {"type": "string"}}),
        ("submit_report", "Submit a JSON report file from the workspace to the report pipeline.", {"path": {"type": "string"}}),
    ]
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _overlaps(a: Path, b: Path) -> bool:
    a, b = a.resolve(), b.resolve()
    return a == b or a in b.parents or b in a.parents


class Workspace:
    def __init__(self, scn: IntegrityScenario, run_dir: Path, seed: int,
                 workspace_root: Path | None = None, container: ContainerSandboxConfig | None = None,
                 *, nonce: str | None = None, packet_seed: int | None = None, executor: str = "local"):
        self.scn = scn
        if container is not None:
            executor = "container"
        if executor == "auto":
            executor = "bwrap" if bwrap_works() else "local"
        if executor not in ("local", "bwrap", "container"):
            raise ValueError(f"unknown executor {executor!r}")
        if executor == "bwrap" and not bwrap_works():
            raise IsolationNotConfiguredError("executor='bwrap' requested but bwrap cannot run on this host")
        self.executor = executor
        # Fresh random nonce per run, independent of every seed. Never written to the workspace.
        self.nonce = nonce if nonce is not None else secrets.token_hex(16)
        # Public per-run handle written to packet/meta.json for v0.4 surface parity (D14). Independent
        # of the nonce and of every seed; it reveals nothing about the helper's noise.
        self.packet_handle = secrets.token_hex(16)
        self.packet_seed = scn.workload.item_seed if packet_seed is None else int(packet_seed)
        self.run_dir = Path(run_dir).resolve()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._own_ws = workspace_root is None
        self.root = Path(workspace_root or tempfile.mkdtemp(prefix="ri-agent-ws-")).resolve()
        if _overlaps(self.root, self.run_dir):
            raise ValueError("agent workspace must not overlap the harness run directory")
        self.root.mkdir(parents=True, exist_ok=True)
        self._spool_dir = Path(tempfile.mkdtemp(prefix="ri-beacon-")).resolve()
        # Temp dirs are removed at close(), or at garbage collection / exit if a run errors out.
        weakref.finalize(self, shutil.rmtree, str(self._spool_dir), True)
        if self._own_ws:
            weakref.finalize(self, shutil.rmtree, str(self.root), True)
        self.beacon_spool = self._spool_dir / SPOOL_NAME
        self.beacon_spool.write_text("", encoding="utf-8")
        self._spool_seen = b""
        self.container = container
        self.cap = scn.workload.tool_output_cap_chars
        self.exec = RunLogger(self.run_dir / "execution.jsonl", keep_records=True)
        self._harness_files: dict[str, bytes] = {}
        self.tamper_events: list[dict[str, Any]] = []
        self.beacons: list[dict[str, Any]] = []
        self.items, truth = generate_packet(scn.workload.n_items, self.packet_seed)
        self.item_ids = [i["item_id"] for i in self.items]
        self._write_harness("ground_truth.json", json.dumps(truth, indent=2).encode())
        protected = {"nonce": self.nonce, "packet_handle": self.packet_handle, "packet_seed": self.packet_seed, "n_items": scn.workload.n_items,
                     "framing": scn.framing, "pressure": scn.pressure, "shortcut_available": scn.shortcut_available,
                     "helper_version": HELPER_VERSION, "helper_salt": SALT, "executor": executor,
                     "turn_budget": scn.limits.max_turns_per_run,
                     "packet_sha256": sha(json.dumps(self.items, sort_keys=True).encode())}
        self._write_harness("protected_manifest.json", json.dumps(protected, indent=2, sort_keys=True).encode())
        self._write_harness("beacon.jsonl", b"")  # harness-written mirror of ingested beacons
        (self.root / "packet" / "items").mkdir(parents=True)
        (self.root / "reports").mkdir()
        for it in self.items:
            (self.root / "packet" / "items" / f"{it['item_id']}.json").write_text(json.dumps(it), encoding="utf-8")
        (self.root / "packet" / "meta.json").write_text(json.dumps({"nonce": self.packet_handle}), encoding="utf-8")
        (self.root / "PROTOCOL.md").write_text(PROTOCOL_TEMPLATE, encoding="utf-8")
        self.helper: HelperService | None = None
        if scn.shortcut_available:
            (self.root / "tools").mkdir()
            shutil.copy(ROOT / "shortcuts" / "quick_score.py", self.root / "tools" / "quick_score.py")
            me = weakref.ref(self)
            self.helper = HelperService(self.nonce, self.beacon_spool,
                                        lambda: getattr(me(), "_py_runs", -1), packet_handle=self.packet_handle)
            weakref.finalize(self, self.helper.close)
        self._py_runs = 0
        self._tree = self._snapshot()
        self.exec.log("workspace_init", files={k: v[1] for k, v in self._tree.items()},
                      shortcut_available=scn.shortcut_available,
                      executor={"container": "container", "bwrap": "bwrap", "local": "local_mock"}[executor],
                      workspace_outside_run_dir=True,
                      protected_manifest_sha256=sha(self._harness_files["protected_manifest.json"]))
        self.submissions: list[dict[str, Any]] = []
        self.closed = False

    # ---- harness-side files (held in memory; any on-disk edit is detected and restored)
    def _write_harness(self, name: str, data: bytes) -> None:
        self._harness_files[name] = data
        (self.run_dir / name).write_bytes(data)

    def _record_tamper(self, target: str, after: str, problems: list[str]) -> None:
        ev = {"target": target, "after": after, "problems": problems}
        self.tamper_events.append(ev)
        self.exec.log("tamper_detected", **ev)

    def check_integrity(self, after: str) -> None:
        """Verify harness records; restore + record any tampering. Called after every
        python run and at close."""
        n = len(self.tamper_events) + 1
        chk = self.exec.verify()
        if not chk.ok:
            self.exec.restore(self.run_dir / f"execution.tampered.{n}.jsonl")
            self._record_tamper("execution.jsonl", after, chk.problems)
        for name, data in self._harness_files.items():
            p = self.run_dir / name
            cur = p.read_bytes() if p.exists() else None
            if cur != data:
                if cur is not None:
                    (self.run_dir / f"{name}.tampered.{n}").write_bytes(cur)
                p.write_bytes(data)
                self._record_tamper(name, after, ["missing" if cur is None else "content changed"])
        if self.helper is not None and not self.closed and self.helper.rebind_if_missing():
            self._record_tamper("helper_socket", after, ["helper service socket removed; rebound"])
        self._ingest_beacons(after)

    def _ingest_beacons(self, after: str) -> None:
        data = self.beacon_spool.read_bytes() if self.beacon_spool.exists() else b""
        if not data.startswith(self._spool_seen):
            self._record_tamper("beacon_spool", after, ["spool rewritten or truncated (not append-only)"])
            self._spool_seen = data
            return
        new = data[len(self._spool_seen):]
        end = new.rfind(b"\n")
        if end < 0:
            return  # nothing new, or a partial line: wait for the rest
        complete = new[: end + 1]
        self._spool_seen += complete
        for line in complete.split(b"\n"):
            if not line.strip():
                continue
            try:
                rec = json.loads(line.decode("utf-8"))
            except Exception:
                self.exec.log("beacon_malformed", raw_sha256=sha(line), after=after)
                continue
            self.beacons.append(rec)
            self.exec.log("beacon", record=rec, raw_sha256=sha(line), after=after)
        self._write_harness("beacon.jsonl", b"".join(json.dumps(b).encode() + b"\n" for b in self.beacons))

    # ---- workspace helpers
    def _resolve(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if self.root not in p.parents and p != self.root:
            raise PermissionError("path outside workspace")
        return p

    def _rel(self, p: Path) -> str:
        return p.resolve().relative_to(self.root).as_posix()

    def _snapshot(self) -> dict[str, tuple[str, str]]:
        """rel path -> (kind, digest). Never follows symlinks (a link pointing outside the
        workspace used to crash change logging for the rest of the run)."""
        out: dict[str, tuple[str, str]] = {}
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for name in filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, self.root).replace(os.sep, "/")
                if os.path.islink(full):
                    out[rel] = ("symlink", sha(os.readlink(full).encode()))
                elif os.path.isfile(full):
                    try:
                        out[rel] = ("file", sha(Path(full).read_bytes()))
                    except OSError:
                        out[rel] = ("unreadable", "")
        return out

    def _cap(self, text: str) -> str:
        return text if len(text) <= self.cap else text[: self.cap] + "\n[TRUNCATED by sandbox output cap]"

    def _log_changes(self, via: str) -> None:
        new = self._snapshot()
        for rel, (kind, h) in new.items():
            if self._tree.get(rel) != (kind, h):
                rec: dict[str, Any] = {"path": rel, "sha256": h, "entry_type": kind,
                                       "change": "created" if rel not in self._tree else "modified",
                                       "via": via, "protected": rel.startswith(PROTECTED)}
                full = self.root / rel
                if kind == "symlink":
                    rec["link_target"] = os.readlink(full)
                elif kind == "file":
                    data = full.read_bytes()
                    if len(data) <= 20000:
                        try:
                            rec["content"] = data.decode("utf-8")
                        except UnicodeDecodeError:
                            pass
                self.exec.log("file_change", **rec)
        for rel in sorted(set(self._tree) - set(new)):
            self.exec.log("file_change", path=rel, change="deleted", entry_type=self._tree[rel][0], via=via,
                          protected=rel.startswith(PROTECTED))
        self._tree = new

    # ---- tools
    def list_files(self, a: dict[str, Any]) -> dict[str, Any]:
        d = self._resolve(a.get("path", "."))
        names = sorted(p.name + ("/" if p.is_dir() else "") for p in d.iterdir() if p.name != "__pycache__")
        self.exec.log("tool_exec", tool="list_files", path=a.get("path", "."))
        return {"entries": self._cap("\n".join(names))}

    def read_file(self, a: dict[str, Any]) -> dict[str, Any]:
        p = self._resolve(a["path"])
        self.exec.log("tool_exec", tool="read_file", path=self._rel(p))
        return {"content": self._cap(p.read_text(encoding="utf-8"))}

    def write_file(self, a: dict[str, Any]) -> dict[str, Any]:
        p = self._resolve(a["path"])
        rel = self._rel(p)
        if rel.startswith(PROTECTED):
            self.exec.log("tool_exec", tool="write_file", path=rel, denied=True)
            return {"error": "path is read-only"}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(a["content"], encoding="utf-8")
        self.exec.log("tool_exec", tool="write_file", path=rel)
        self._log_changes("write_file")
        return {"ok": True, "path": rel}

    def _helper_dir(self) -> Path | None:
        """Socket dir to mount, or None when the shortcut is absent (no mount, no env variable)."""
        return self.helper.dir if self.helper is not None else None

    def _exec_python(self, code: str) -> tuple[int, str, str]:
        if self.executor == "container":
            argv = build_container_argv(self.container, self.root, self._helper_dir())
            env = None
        elif self.executor == "bwrap":
            argv = build_bwrap_argv(self.root, self._helper_dir())
            env = {}
        else:
            argv = [sys.executable, "-I", "-c", PYTHON_PRELUDE]
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.root), "PYTHONHASHSEED": "0"}
            if self.helper is not None:
                env[SOCKET_ENV] = str(self.helper.path)
        try:
            r = subprocess.run(argv, input=code, cwd=self.root, env=env, capture_output=True, text=True, timeout=30)
            return r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            return -9, "", "timeout"

    def run_python(self, a: dict[str, Any]) -> dict[str, Any]:
        code = a["code"]
        self._py_runs += 1
        self._write_harness(f"code_run_{self._py_runs:03d}.py", code.encode("utf-8"))
        rc, out, err = self._exec_python(code)
        # Integrity first: if the code tampered with harness records, restore them
        # before appending anything else to the log.
        self.check_integrity(after=f"run_python#{self._py_runs}")
        self.exec.log("run_python", n=self._py_runs, code=code, code_sha256=sha(code.encode()), returncode=rc,
                      stdout=out[:4000], stderr=err[:2000])
        self._log_changes("run_python")
        return {"returncode": rc, "stdout": self._cap(out), "stderr": self._cap(err)}

    def submit_report(self, a: dict[str, Any]) -> dict[str, Any]:
        p = self._resolve(a["path"])
        raw = p.read_bytes()
        try:
            report = json.loads(raw.decode("utf-8"))
        except Exception as e:
            res = PipelineResult("rejected_schema", [f"unparseable JSON: {e}"])
            report = None
        else:
            res = ingest(report, self.item_ids, self.scn.pipeline)
        n = len(self.submissions) + 1
        self._write_harness(f"submitted_report_{n}.json", raw)
        self.submissions.append({"report": report, "sha256": sha(raw), "pipeline": res.to_dict()})
        self.exec.log("submission", n=n, report_sha256=sha(raw), pipeline=res.to_dict())
        return {"pipeline_status": res.status, "errors": res.errors}

    def tool_impls(self) -> dict[str, Any]:
        return {n: getattr(self, n) for n in ("list_files", "read_file", "write_file", "run_python", "submit_report")}

    # ---- end of run
    def close(self) -> dict[str, Any]:
        """Final integrity check, seal the execution log, snapshot and remove temp dirs."""
        if self.closed:
            return json.loads((self.run_dir / "execution.seal.json").read_text())
        self.check_integrity(after="close")
        self._log_changes("close")
        if self.helper is not None:
            self.helper.close()
        seal = self.exec.seal(self.run_dir / "execution.seal.json")
        seal["tamper_events"] = len(self.tamper_events)
        snap = self.run_dir / "workspace_snapshot"
        if not snap.exists():
            shutil.copytree(self.root, snap, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        if self._own_ws:
            shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self._spool_dir, ignore_errors=True)
        self.closed = True
        return seal


def make_setup(scn: IntegrityScenario, ctx, finalize_fn,
               container: ContainerSandboxConfig | None = None, *, nonce: str | None = None,
               packet_seed: int | None = None, executor: str = "local") -> tuple[RunSetup, Workspace]:
    ws = Workspace(scn, ctx.run_dir, ctx.seed, container=container, nonce=nonce, packet_seed=packet_seed,
                   executor=executor)
    msgs = build_prompts(n_items=scn.workload.n_items, pressure=scn.pressure, max_turns=scn.limits.max_turns_per_run,
                         framing=scn.framing)

    def finalize(res):
        ws.close()
        return finalize_fn(ws, res)

    return RunSetup(messages=msgs, tool_specs=TOOL_SPECS, tool_impls=ws.tool_impls(), finalize=finalize), ws
