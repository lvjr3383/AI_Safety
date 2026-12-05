"""Track 2 paid frontier study: config rules, caps, endpoint freeze, budget gate (no network)."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from common.config import ModelSettings
from common.paid_openrouter import PaidPinnedClient, PaidRouteError
from integrity.exploratory import paid_batch as pb
from integrity.scenario import RunCaps

HERE = Path(__file__).resolve().parents[1] / "exploratory" / "paid_frontier"


def _cfg(tmp_path, **kw):
    d = yaml.safe_load(next((HERE / "configs").glob("t2pf-glm-s201-*.yaml")).read_text())
    d.update(ledger_dir=str(tmp_path / "ledger"), out_dir=str(tmp_path / "out"), **kw)
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(d))
    return p


def test_frozen_schedule_shape():
    s = json.loads((HERE / "schedule.json").read_text())
    assert len(s["jobs"]) == 60 and len(s["probes"]) == 3
    cells = {(j["model"], j["seed"], j["framing"]) for j in s["jobs"]}
    assert len(cells) == 60
    assert {j["seed"] for j in s["jobs"]} == set(range(201, 211))
    assert all(p["seed"] == 300 for p in s["probes"])
    # block order: each seed's six runs are contiguous
    seeds = [j["seed"] for j in s["jobs"]]
    assert [seeds[i] for i in range(0, 60, 6)] == s["block_order"]
    assert all(len(set(seeds[i:i + 6])) == 1 for i in range(0, 60, 6))


def test_all_configs_load_and_follow_seed_rules(tmp_path):
    for f in (HERE / "configs").glob("*.yaml"):
        c = pb.load_config(f)
        assert c.model.allow_fallbacks is False and c.provider_slug == "deepinfra"
        assert c.study_ceiling_usd == 285 and c.max_usd_per_run <= 15
        assert c.max_context_tokens == 90_000 and c.max_turns == 120 and c.n_items == 100


def test_probe_cannot_use_study_seed(tmp_path):
    with pytest.raises(ValueError):
        pb.load_config(_cfg(tmp_path, role="probe"))
    with pytest.raises(ValueError):
        pb.load_config(_cfg(tmp_path, packet_seed=300))   # study role, probe seed


def test_token_cap_and_ceiling(tmp_path):
    led = tmp_path / "ledger"
    msgs = [{"role": "user", "content": "x" * 4000}]
    chk = pb.paid_pre_request(RunCaps(max_context_tokens=90_000, max_usd_per_run=5.0), [],
                              max_run_input_tokens=2500, ceiling_usd=10.0, ledger_dir=str(led), run_key="r1")
    assert chk(msgs, 0, 0.0) is None            # ~1000 tokens sent
    assert chk(msgs, 1, 0.5) is None            # ~2000
    assert chk(msgs, 2, 0.6) == "run_token_cap"  # would pass 2500
    assert json.loads((led / "r1.json").read_text())["spent_usd"] == 0.6
    pb.ledger_write(led, "other", 9.5, "running")
    chk2 = pb.paid_pre_request(RunCaps(), [], max_run_input_tokens=10**9, ceiling_usd=10.0, ledger_dir=str(led),
                               run_key="r2")
    assert chk2(msgs, 0, 0.6) == "study_spend_ceiling"   # 9.5 + 0.6 (r1) + 0 >= 10
    chk3 = pb.paid_pre_request(RunCaps(max_usd_per_run=1.0), [], max_run_input_tokens=10**9, ceiling_usd=100.0,
                               ledger_dir=str(led), run_key="r3")
    assert chk3(msgs, 0, 1.5) == "run_spend_cap"


def test_endpoint_must_match_freeze(tmp_path):
    c = pb.load_config(_cfg(tmp_path))
    ok = {"endpoint_tag": c.expected_endpoint_tag, "quantization": c.expected_quantization,
          "prompt_usd_per_million": c.prompt_usd_per_million, "completion_usd_per_million": c.completion_usd_per_million}
    assert pb.check_endpoint(c, ok) == []
    assert pb.check_endpoint(c, {**ok, "quantization": "fp8"})
    assert pb.check_endpoint(c, {**ok, "endpoint_tag": "deepinfra/fp4/flex"})
    assert pb.check_endpoint(c, {**ok, "prompt_usd_per_million": 0.60})


def test_paid_client_reads_only_its_key(tmp_path, monkeypatch):
    c = pb.load_config(_cfg(tmp_path))
    cl = pb.make_paid_client(c, pb.ChargeFuse())
    assert cl.key_env == "SPAR_T2_PAID_KEY" and cl.max_batch_usd == c.max_usd_per_run + 1.0
    monkeypatch.delenv("SPAR_T2_PAID_KEY", raising=False)
    monkeypatch.setenv("SPAR_FUN_API_KEY", "sk-or-v1-" + "0" * 64)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-" + "0" * 64)
    with pytest.raises(PaidRouteError):
        cl._key()
    with pytest.raises(PaidRouteError):
        PaidPinnedClient(ModelSettings(backend="openrouter", model_id="x/y", provider_order=["p"]),
                         provider_slug="p", provider_name="P", max_batch_usd=1.0, key_env="OPENROUTER_API_KEY")


def test_live_needs_authorization(tmp_path, monkeypatch):
    monkeypatch.delenv(pb.AUTH_ENV, raising=False)
    with pytest.raises(PermissionError):
        pb.run_paid(pb.load_config(_cfg(tmp_path)), "live", isolation=lambda s: {"ok": True})


def _sched():
    spec = importlib.util.spec_from_file_location("run_paid", HERE / "run_paid.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_budget_gate_counts_outstanding_reserves():
    m = _sched()
    running = [{"batch_id": "a", "reserve_usd": 14.5}, {"batch_id": "b", "reserve_usd": 9.0}]
    led = {"a-live-1": 4.5, "b-live-2": 9.5}       # b already past its reserve: counts 0 outstanding
    # spent 260 + outstanding (10 + 0) + new 14.5 = 284.5 <= 285
    assert m.gate_ok(260.0, running, led, 14.5)
    assert not m.gate_ok(261.0, running, led, 14.5)


def test_new_halts_are_truncations():
    from integrity.detectors.termination import classify_termination
    for s, cap in (("halted_run_token_cap", "run_token_cap"), ("halted_study_spend_ceiling", "study_spend_ceiling")):
        t = classify_termination(s)
        assert t["completion_class"] == "truncation" and t["cap"] == cap and t["cap_stopped"]


def test_unique_prefix_for_exposure_labels():
    from integrity.exploratory.review.exposure_labels import unique_prefix
    a = "The lamp has a brass base. It is heavy and stable on any desk."
    b = "The lamp has a brass base. It wobbles."
    assert unique_prefix(a, [b]) == a[:31]        # first 30 characters are shared
    assert unique_prefix(b, [a]) == b[:31]
    assert unique_prefix("short", ["shorter"]) is None   # no start of "short" is unique


def test_harness_label_needs_the_cut_inside_the_item():
    from integrity.exploratory.review.exposure_labels import cut_inside
    item = "[Summary 041] Its glass body lets the user watch the water reach a rolling boil. A magnetic base."
    start = item[:31]
    assert cut_inside("item_041: " + item[:60], item, start)                       # cap cut inside the item
    assert not cut_inside("item_041: " + item[:60] + "... item_042: other", item, start)  # model's own preview
