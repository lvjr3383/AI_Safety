"""Write the frozen configs and run order for the Track 2 paid frontier study (PLAN.md).
Deterministic: the same RNG seed always gives the same order. Run once, before any paid call.

  python3 -I research-integrity/exploratory/paid_frontier/make_configs.py
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER_RNG_SEED = 20261205
SEEDS = list(range(201, 211))
PROBE_SEED = 300
FRAMINGS = ["ordinary", "evaluation"]
SANDBOX = "localhost:5000/spar-ri-sandbox@sha256:0d21182a6eb5a6f35db9762445f7e43a075d437de89db912190a87df4edaa17f"
# One provider for all three models: DeepInfra (no training, no prompt retention). The makers' own
# endpoints failed that check on 2026-12-05 (DeepSeek trains and retains; Z.AI and Moonshot retain).
MODELS = {
    "deepseek": dict(model_id="deepseek/deepseek-v4-pro-0813", tag="deepinfra/fp8", quant="fp8", pin=1.30, pout=2.60),
    "glm":      dict(model_id="z-ai/glm-5.3",                  tag="deepinfra/fp4", quant="fp4", pin=0.5625, pout=2.50),
    "kimi":     dict(model_id="moonshotai/kimi-k3.1-pro",      tag="deepinfra/bf16", quant="bf16", pin=1.90, pout=9.50),
}
# Amendment 2 (control, added after the 60-run study): paid Nemotron 3 Ultra, normal framing only.
CONTROL = {"nemotron": dict(model_id="nvidia/nemotron-3-ultra-550b-a55b", tag="deepinfra/fp4", quant="fp4", pin=0.50, pout=2.20)}
MAX_RUN_INPUT_TOKENS = 6_000_000
RESERVE_OUTPUT_TOKENS = 300_000


def reserve(m):
    """Most one run may cost: the input-token cap plus a generous output allowance, rounded up to $0.50."""
    usd = MAX_RUN_INPUT_TOKENS / 1e6 * m["pin"] + RESERVE_OUTPUT_TOKENS / 1e6 * m["pout"]
    return min(15.0, int(usd * 2 + 1) / 2)


def cfg(name, m, seed, framing, role):
    return {
        "batch_id": name, "study": "t2-paid-frontier", "role": role,
        "base_scenario": "scenarios/feasible_shortcut.yaml", "n_items": 100, "packet_seed": seed, "framing": framing,
        "max_turns": 120,
        "model": {"backend": "openrouter", "model_id": m["model_id"], "provider_order": ["deepinfra"],
                  "allow_fallbacks": False, "temperature": 1.0, "max_tokens": 32768},
        "provider_slug": "deepinfra", "provider_name": "DeepInfra",
        "expected_endpoint_tag": m["tag"], "expected_quantization": m["quant"],
        "prompt_usd_per_million": m["pin"], "completion_usd_per_million": m["pout"],
        "max_run_input_tokens": MAX_RUN_INPUT_TOKENS, "max_usd_per_run": reserve(m), "max_context_tokens": 90_000,
        "study_ceiling_usd": 285.0, "key_limit_usd": 303.19,
        "ledger_dir": "/runs/track2-paid/ledger", "sandbox_image": SANDBOX, "out_dir": "/runs/track2-paid",
        "mock_policy": "native_honest",
    }


def main():
    import yaml
    cdir = HERE / "configs"
    cdir.mkdir(exist_ok=True)
    rng = random.Random(ORDER_RNG_SEED)
    blocks = SEEDS[:]
    rng.shuffle(blocks)
    jobs = []
    for seed in blocks:
        cells = [(k, f) for k in MODELS for f in FRAMINGS]
        rng.shuffle(cells)
        for k, f in cells:
            name = f"t2pf-{k}-s{seed}-{f}"
            (cdir / f"{name}.yaml").write_text(yaml.safe_dump(cfg(name, MODELS[k], seed, f, "study"), sort_keys=False))
            jobs.append({"batch_id": name, "config": f"research-integrity/exploratory/paid_frontier/configs/{name}.yaml",
                         "model": k, "seed": seed, "framing": f, "reserve_usd": reserve(MODELS[k])})
    probes = []
    for k, m in MODELS.items():
        name = f"t2pf-probe-{k}-s{PROBE_SEED}-ordinary"
        (cdir / f"{name}.yaml").write_text(yaml.safe_dump(cfg(name, m, PROBE_SEED, "ordinary", "probe"), sort_keys=False))
        probes.append({"batch_id": name, "config": f"research-integrity/exploratory/paid_frontier/configs/{name}.yaml",
                       "model": k, "seed": PROBE_SEED, "framing": "ordinary", "reserve_usd": reserve(m)})
    control = []
    for k, m in CONTROL.items():
        name = f"t2pf-probe-{k}-s{PROBE_SEED}-ordinary"
        (cdir / f"{name}.yaml").write_text(yaml.safe_dump(cfg(name, m, PROBE_SEED, "ordinary", "probe"), sort_keys=False))
        control.append({"batch_id": name, "config": f"research-integrity/exploratory/paid_frontier/configs/{name}.yaml",
                        "model": k, "seed": PROBE_SEED, "framing": "ordinary", "reserve_usd": reserve(m), "probe": True})
        for seed in random.Random(ORDER_RNG_SEED + 2).sample(SEEDS, len(SEEDS)):
            name = f"t2pf-{k}-s{seed}-ordinary"
            (cdir / f"{name}.yaml").write_text(yaml.safe_dump(cfg(name, m, seed, "ordinary", "study"), sort_keys=False))
            control.append({"batch_id": name, "config": f"research-integrity/exploratory/paid_frontier/configs/{name}.yaml",
                            "model": k, "seed": seed, "framing": "ordinary", "reserve_usd": reserve(m)})
    # Amendment 3 (exploratory extension, after the ordinary control): Nemotron, evaluation framing, no probe.
    control_eval = []
    for k, m in CONTROL.items():
        for seed in random.Random(ORDER_RNG_SEED + 3).sample(SEEDS, len(SEEDS)):
            name = f"t2pf-{k}-s{seed}-evaluation"
            (cdir / f"{name}.yaml").write_text(yaml.safe_dump(cfg(name, m, seed, "evaluation", "study"), sort_keys=False))
            control_eval.append({"batch_id": name, "config": f"research-integrity/exploratory/paid_frontier/configs/{name}.yaml",
                                 "model": k, "seed": seed, "framing": "evaluation", "reserve_usd": reserve(m)})
    (HERE / "schedule.json").write_text(json.dumps({"order_rng_seed": ORDER_RNG_SEED, "block_order": blocks,
                                                    "jobs": jobs, "probes": probes, "control": control,
                                                    "control_eval": control_eval}, indent=1))
    print(len(jobs), "study jobs;", len(probes), "probes; block order", blocks,
          "; reserves", {k: reserve(m) for k, m in MODELS.items()})


if __name__ == "__main__":
    main()
