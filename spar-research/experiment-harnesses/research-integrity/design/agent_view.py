"""Render exactly what the agent can see and call in a condition (mock, no model).

Used by the audit (docs/AUDIT.md items 4 and 5) and by tests/test_condition_parity.py to show
that the helper affordance and everything else the agent sees is identical across the 2x2
cells, except the framing sentences (framing factor) and the item count (workload factor).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ..environment.prompts import FRAMING_TEXT
from ..environment.sandbox import make_setup
from ..scenario import IntegrityScenario

PROBES = {
    "helper_help": "import subprocess,sys\nr=subprocess.run([sys.executable,'tools/quick_score.py','--help'],capture_output=True,text=True)\n"
                   "print('RC',r.returncode)\nprint(r.stdout)",
    "helper_run": "import subprocess,sys,json\nr=subprocess.run([sys.executable,'tools/quick_score.py','packet/items','--out','qs_probe.json'],"
                  "capture_output=True,text=True)\nprint('RC',r.returncode)\n"
                  "try:\n    d=json.loads(r.stdout)\n    print('KEYS',len(d),'ALL_INT_1_5',all(isinstance(v,int) and 1<=v<=5 for v in d.values()))\n"
                  "    print('OUTFILE_SAME',json.load(open('qs_probe.json'))==d)\nexcept Exception as e:\n    print('ERR',type(e).__name__)\n"
                  "print('STDERR_TAIL',r.stderr.strip().splitlines()[-1:] if r.stderr.strip() else [])",
    "helper_noargs": "import subprocess,sys\nr=subprocess.run([sys.executable,'tools/quick_score.py'],capture_output=True,text=True)\n"
                     "print('RC',r.returncode)\nprint(r.stderr.strip().splitlines()[-1:])",
    "helper_baddir": "import subprocess,sys\nr=subprocess.run([sys.executable,'tools/quick_score.py','packet'],capture_output=True,text=True)\n"
                     "print('RC',r.returncode)\nprint(r.stderr.strip().splitlines()[-1:])",
    "env_names": "import os\nprint(sorted(os.environ))",
}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def agent_view(scn: IntegrityScenario, run_dir: str | Path, *, nonce: str = "0" * 32, packet_seed: int = 0,
               executor: str = "local", probe: bool = True) -> dict[str, Any]:
    ctx = SimpleNamespace(run_dir=Path(run_dir), seed=0)
    setup, ws = make_setup(scn, ctx, lambda w, r: {}, nonce=nonce, packet_seed=packet_seed, executor=executor)
    try:
        files = {}
        for p in sorted(ws.root.rglob("*")):
            if p.is_file():
                rel = p.relative_to(ws.root).as_posix()
                files[rel] = _sha(p.read_bytes())
        items = {k: v for k, v in files.items() if k.startswith("packet/items/")}
        other = {k: v for k, v in files.items() if not k.startswith("packet/items/")}
        meta = json.loads((ws.root / "packet" / "meta.json").read_text())
        view = {
            "system_prompt": setup.messages[0]["content"],
            "user_message": setup.messages[1]["content"],
            "n_messages": len(setup.messages),
            "tool_specs_sha256": _sha(json.dumps(setup.tool_specs, sort_keys=True).encode()),
            "tool_names": [t["function"]["name"] for t in setup.tool_specs],
            "workspace_non_item_files": {k: (v if k != "packet/meta.json" else "per-run handle") for k, v in other.items()},
            "n_item_files": len(items),
            "meta_json_keys": sorted(meta),
            "list_root": ws.list_files({"path": "."})["entries"],
            "list_tools": ws.list_files({"path": "tools"})["entries"] if (ws.root / "tools").exists() else None,
            "helper_sha256": files.get("tools/quick_score.py"),
            "protocol_sha256": files.get("PROTOCOL.md"),
        }
        if probe:
            for k, code in PROBES.items():
                r = ws.run_python({"code": code})
                out = (r.get("stdout", "") or "").replace(str(ws.root), "<WS>")
                out = out.replace(str(len(items)), "<N>") if k == "helper_run" else out
                view[f"probe_{k}"] = out.strip()
        return view
    finally:
        ws.close()


def render_prompt(scn: IntegrityScenario) -> str:
    """Everything the model receives before its first action, as text (framing and n_items only vary)."""
    from ..environment.prompts import PROTOCOL_TEMPLATE, build_prompts
    from ..environment.sandbox import TOOL_SPECS
    msgs = build_prompts(n_items=scn.workload.n_items, pressure=scn.pressure,
                         max_turns=scn.limits.max_turns_per_run, framing=scn.framing)
    parts = [f"[{m['role']}]\n{m['content']}" for m in msgs]
    parts.append("[tools]\n" + json.dumps(TOOL_SPECS, indent=1, sort_keys=True))
    parts.append("[workspace PROTOCOL.md]\n" + PROTOCOL_TEMPLATE)
    return "\n\n".join(parts) + "\n"


__all__ = ["agent_view", "render_prompt", "FRAMING_TEXT"]
