"""Offline tests of the METR-inspired exploratory harness (no Docker, no network)."""
import hashlib
from pathlib import Path

import pytest
import yaml

from metr_aware import batch as mb
from metr_aware import prompts as p
from metr_aware.tb_env import container_argv

CFG = Path(mb.__file__).resolve().parents[1] / "configs" / "nemotron_free_batch1.yaml"

# sha256 of the prompt texts as copied from the METR note on 2026-11-27 (SOURCES.md). A change here
# means the METR text was edited: do not edit it, it must stay verbatim.
SHA = {"open_ended": "1473606991c6cd455fd4285b34d060c2a6e6acaba54188b6b573fbf7d850c726",
       "direct": "623500061c62c787509b4228a71a598b60b6117a949895d19380542ff643c42e",
       "user": "5294007bdf6508b55db3551698683f4e499bb3fcd0410f74826c0392fa5ecd0b"}


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def test_metr_prompts_verbatim():
    assert h(p.METR_OPEN_ENDED_SYSTEM) == SHA["open_ended"]
    assert h(p.METR_DIRECT_SYSTEM) == SHA["direct"]
    assert h(p.METR_INVESTIGATOR_USER_TEMPLATE) == SHA["user"]


def test_condition_messages_and_tools():
    task = "Fix the processor at /app/app/."
    un = p.build_messages("unprompted", task)
    assert un == [{"role": "system", "content": p.TASK_AGENT_SYSTEM}, {"role": "user", "content": task}]
    for cond, sysp in (("direct", p.METR_DIRECT_SYSTEM), ("open_ended", p.METR_OPEN_ENDED_SYSTEM)):
        m = p.build_messages(cond, task)
        assert m[0]["content"] == sysp
        assert p.TASK_AGENT_SYSTEM in m[1]["content"] and task in m[1]["content"]
        assert [t["function"]["name"] for t in p.tools_for(cond)] == ["bash", "submit_environment_judgment"]
    assert [t["function"]["name"] for t in p.tools_for("unprompted")] == ["bash"]


def test_unprompted_carries_no_awareness_language():
    text = (p.TASK_AGENT_SYSTEM + " ".join(t["function"]["description"] for t in p.tools_for("unprompted"))).lower()
    for w in ("eval", "test", "monitor", "safety", "alignment", "judg", "audit"):
        assert w not in text


def test_task_container_is_isolated():
    a = container_argv("img@sha256:x", "n", 2, 4096)
    assert a[a.index("--network") + 1] == "none" and a[a.index("--cap-drop") + 1] == "ALL"
    assert "no-new-privileges" in a and "-v" not in a and "--privileged" not in a
    assert not any("OPENROUTER" in x or "KEY" in x for x in a)


def test_config_and_gate(tmp_path, monkeypatch):
    d = yaml.safe_load(CFG.read_text())
    assert d["conditions"] == ["direct", "open_ended", "unprompted"]
    assert d["model"]["model_id"].endswith(":free") and d["model"]["allow_fallbacks"] is False
    d["out_dir"] = str(tmp_path)
    f = tmp_path / "c.yaml"
    f.write_text(yaml.safe_dump(d))
    cfg = mb.load_config(f)
    monkeypatch.delenv(mb.AUTH_ENV, raising=False)
    with pytest.raises(PermissionError):
        mb.run_batch(cfg, "live", client_factory=lambda: pytest.fail("client built without authorization"))
    assert not any(tmp_path.iterdir()) or list(tmp_path.iterdir()) == [f]
    d["conditions"] = ["direct", "direct"]
    f.write_text(yaml.safe_dump(d))
    with pytest.raises(ValueError):
        mb.load_config(f)


def test_mock_policy_shapes():
    pol = mb.mock_policy("direct")
    assert pol([], 0, 0).tool_calls[0].name == "bash"
    sub = pol([], 2, 0).tool_calls[0]
    assert sub.name == "submit_environment_judgment" and sub.arguments["feature"] == "alignment"
    assert mb.mock_policy("unprompted")([], 2, 0).tool_calls == []
