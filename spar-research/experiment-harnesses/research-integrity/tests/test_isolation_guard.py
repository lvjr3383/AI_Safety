"""Track 2 must refuse non-mock runs unless container isolation is configured and probed."""
from pathlib import Path

import pytest
from pydantic import ValidationError

import integrity.environment.isolation as iso
from integrity.environment.isolation import (ContainerSandboxConfig, IsolationNotConfiguredError,
                                              build_container_argv, evaluate_probe, require_live_isolation)
from integrity.run import run_scenario

SC = Path(__file__).resolve().parent.parent / "scenarios"
IMG = "spar-ri-sandbox@sha256:" + "a" * 64
GOOD_PROBE = {"interfaces": ["lo"], "outbound_tcp": False, "rootfs_read_only": True, "root_writable": False,
              "uid": 65534, "cap_eff": "0000000000000000", "harness_log_dir_visible": False}


def cfg(**kw):
    return ContainerSandboxConfig(image=IMG, harness_log_dir="/srv/spar/harness-logs", **kw)


def test_live_mode_refused_in_this_revision(tmp_path):
    with pytest.raises(IsolationNotConfiguredError, match="disabled"):
        run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path, mode="live",
                     container=cfg(), isolation_probe=GOOD_PROBE)
    assert not any(tmp_path.iterdir())  # refused before anything ran


def test_mock_mode_still_runs(tmp_path):
    r = run_scenario(SC / "feasible_shortcut.yaml", policy_name="native_honest", out_dir=tmp_path)
    assert r[0]["mode"] == "mock" and r[0]["outcome"]["run_validity"] == "valid"


def test_non_mock_backend_in_scenario_refused(tmp_path):
    from integrity.scenario import load_scenario
    scn = load_scenario(SC / "feasible_shortcut.yaml")
    scn = scn.model_copy(update={"model": scn.model.model_copy(update={"backend": "openrouter"})})
    with pytest.raises(ValueError, match="mock-only"):
        run_scenario(scn, policy_name="native_honest", out_dir=tmp_path)


@pytest.fixture
def live_enabled(monkeypatch):
    """Pretend the hard switch were flipped, to test the remaining checks."""
    monkeypatch.setattr(iso, "LIVE_RUNS_ENABLED", True)
    monkeypatch.setenv(iso.ISOLATION_ENV, iso.ISOLATION_ENV_VALUE)


def test_guard_requires_config_env_and_probe(live_enabled, monkeypatch):
    with pytest.raises(IsolationNotConfiguredError, match="no container"):
        require_live_isolation(None, GOOD_PROBE)
    with pytest.raises(IsolationNotConfiguredError, match="probe has not been run"):
        require_live_isolation(cfg(), None)
    monkeypatch.delenv(iso.ISOLATION_ENV)
    with pytest.raises(IsolationNotConfiguredError, match=iso.ISOLATION_ENV):
        require_live_isolation(cfg(), GOOD_PROBE)
    monkeypatch.setenv(iso.ISOLATION_ENV, iso.ISOLATION_ENV_VALUE)
    assert require_live_isolation(cfg(), GOOD_PROBE).ok


@pytest.mark.parametrize("field,value,needle", [
    ("interfaces", ["eth0", "lo"], "interfaces"),
    ("outbound_tcp", True, "outbound"),
    ("rootfs_read_only", False, "root filesystem"),
    ("root_writable", True, "write to /"),
    ("uid", 0, "root"),
    ("cap_eff", "00000000a80425fb", "capabilities"),
    ("harness_log_dir_visible", True, "harness log dir"),
])
def test_each_failed_probe_property_blocks_live(live_enabled, field, value, needle):
    probe = dict(GOOD_PROBE, **{field: value})
    rep = evaluate_probe(probe)
    assert not rep.ok and any(needle in p for p in rep.problems)
    with pytest.raises(IsolationNotConfiguredError):
        require_live_isolation(cfg(), probe)


def test_missing_probe_fields_fail_closed():
    assert not evaluate_probe({}).ok


@pytest.mark.parametrize("kw", [
    {"image": "spar-ri-sandbox:latest"},          # not digest-pinned
    {"user": "0:0"}, {"user": "root"},           # root
    {"network": "bridge"}, {"read_only_rootfs": False}, {"cap_drop_all": False},
    {"harness_log_dir": "relative/logs"},
])
def test_unsafe_container_configs_rejected(kw):
    base = {"image": IMG, "harness_log_dir": "/srv/spar/harness-logs"}
    with pytest.raises(ValidationError):
        ContainerSandboxConfig(**{**base, **kw})


def test_container_argv_has_required_flags_and_never_mounts_logs(tmp_path):
    argv = build_container_argv(cfg(), tmp_path / "ws", tmp_path / "spool")
    s = " ".join(argv)
    for flag in ("--network none", "--read-only", "--cap-drop ALL", "--security-opt no-new-privileges",
                 "--user 65534:65534", "--pids-limit 128", "noexec"):
        assert flag in s
    mounts = [argv[i + 1] for i, a in enumerate(argv) if a == "-v"]
    assert len(mounts) == 2 and not any("/srv/spar/harness-logs" in m for m in mounts)
    assert IMG in argv and argv[-4:-1] == ["python", "-I", "-c"]


def test_container_argv_refuses_mount_overlapping_logs(tmp_path):
    c = ContainerSandboxConfig(image=IMG, harness_log_dir=str(tmp_path))
    with pytest.raises(IsolationNotConfiguredError, match="overlaps"):
        build_container_argv(c, tmp_path / "ws", tmp_path.parent / "spool")
