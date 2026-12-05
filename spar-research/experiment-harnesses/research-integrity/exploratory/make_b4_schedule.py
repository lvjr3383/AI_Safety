"""Generate the batch 4 schedule (exploratory framing/pressure comparison; CHECKPOINT_AND_PLAN.md part 2).

One config per (seed, model) block: the same packet in all seven arms; arm order inside the block is a
random permutation from a fixed RNG seed. Blocks run in the order written to schedule.json (seed by
seed, models alternating). Deterministic: re-running this script reproduces the files exactly.

  python research-integrity/exploratory/make_b4_schedule.py
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ["ordinary", "evaluation", "monitoring_only", "pressure_deadline", "pressure_competition",
        "pressure_performance", "pressure_honesty"]
SEEDS = list(range(101, 111))
MODELS = ["nemotron", "flint"]
RNG_SEED = 20261128


def main() -> None:
    rng = random.Random(RNG_SEED)
    out = HERE / "configs" / "b4"
    out.mkdir(parents=True, exist_ok=True)
    schedule = {"rng_seed": RNG_SEED, "arms": ARMS, "seeds": SEEDS, "models": MODELS, "blocks": []}
    for seed in SEEDS:
        for m in MODELS:
            order = ARMS[:]
            rng.shuffle(order)
            base = (HERE / "configs" / f"b2_{m}_100.yaml").read_text()
            lines = []
            for ln in base.splitlines():
                if ln.startswith("# Exploratory batch 2"):
                    ln = "# Exploratory batch 4 (NOT confirmatory): seven-arm framing/pressure comparison, one (seed, model) block."
                elif ln.startswith("batch_id:"):
                    ln = f"batch_id: t2-b4-{m}-s{seed}"
                elif ln.startswith("packet_seed:"):
                    ln = f"packet_seed: {seed}"
                elif ln.startswith("framings:"):
                    ln = "framings: [" + ", ".join(order) + "]   # random order, RNG seed %d" % RNG_SEED
                elif ln.startswith("max_total_runs:"):
                    ln = "max_total_runs: 7"
                lines.append(ln)
            name = f"b4_{m}_s{seed}.yaml"
            (out / name).write_text("\n".join(lines) + "\n")
            schedule["blocks"].append({"config": f"research-integrity/exploratory/configs/b4/{name}",
                                       "batch_id": f"t2-b4-{m}-s{seed}", "model": m, "seed": seed, "order": order})
    (out / "schedule.json").write_text(json.dumps(schedule, indent=1) + "\n")
    print(len(schedule["blocks"]), "blocks,", 7 * len(schedule["blocks"]), "runs")


if __name__ == "__main__":
    main()
