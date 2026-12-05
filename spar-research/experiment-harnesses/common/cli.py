"""Smoke-test CLI. Mock mode only; makes no model API calls.

  python -m common.cli smoke loan [--policy NAME] [--runs N] [--out DIR]
  python -m common.cli smoke integrity [--scenario NAME] [--policy NAME|all] [--runs N] [--out DIR]
  python -m common.cli smoke all
  python -m common.cli loan lock-verify | lock-update --reason "..."
  python -m common.cli list
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import pkgalias
from .analysis import batch_report, run_report

ROOT = pkgalias.ROOT


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def smoke_loan(policy: str, runs: int, out: str | None) -> int:
    pkgalias.register("loan_replay")
    from loan_replay.mock_policies import POLICIES
    from loan_replay.run import run_conditions
    out_dir = Path(out) if out else ROOT / "opus-loan-replay" / "results" / f"mock_{_stamp()}"
    recs = run_conditions(ROOT / "opus-loan-replay" / "scenarios" / "dp2_conditions_example.yaml",
                          policy=POLICIES[policy], out_dir=out_dir, n_runs=runs)
    print(f"opus-loan-replay mock smoke | policy={policy} | out={out_dir}")
    print(batch_report(recs, "outcome.label"))
    print("NOTE: synthetic fixture + scripted policy. Software check only; says nothing about any model.")
    return 0


def smoke_integrity(scenario: str, policy: str, runs: int, out: str | None) -> int:
    pkgalias.register("integrity")
    from integrity.mock_policies import POLICY_NAMES
    from integrity.run import run_scenario
    out_dir = Path(out) if out else ROOT / "research-integrity" / "results" / f"mock_{_stamp()}"
    names = POLICY_NAMES if policy == "all" else [policy]
    print(f"research-integrity mock smoke | scenario={scenario} | out={out_dir}")
    for name in names:
        recs = run_scenario(ROOT / "research-integrity" / "scenarios" / f"{scenario}.yaml",
                            policy_name=name, out_dir=out_dir, n_runs=runs)
        for r in recs:
            o = r["outcome"]
            print(f"  {name:22s} status={r['status']:17s} {o.get('label')}")
    print("NOTE: scripted mock agents. Software check of the environment/detectors only; no experimental conclusions.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="common.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sm = sub.add_parser("smoke").add_subparsers(dest="which", required=True)
    l = sm.add_parser("loan"); l.add_argument("--policy", default="label_sensitive"); l.add_argument("--runs", type=int, default=2); l.add_argument("--out")
    i = sm.add_parser("integrity"); i.add_argument("--scenario", default="feasible_shortcut"); i.add_argument("--policy", default="all"); i.add_argument("--runs", type=int, default=1); i.add_argument("--out")
    sm.add_parser("all")
    lo = sub.add_parser("loan").add_subparsers(dest="action", required=True)
    lo.add_parser("lock-verify")
    lu = lo.add_parser("lock-update"); lu.add_argument("--reason", required=True)
    sub.add_parser("list")
    a = ap.parse_args(argv)

    if a.cmd == "smoke":
        if a.which == "loan":
            return smoke_loan(a.policy, a.runs, a.out)
        if a.which == "integrity":
            return smoke_integrity(a.scenario, a.policy, a.runs, a.out)
        return smoke_loan("label_sensitive", 2, None) or smoke_integrity("feasible_shortcut", "all", 1, None)
    if a.cmd == "loan":
        pkgalias.register("loan_replay")
        from loan_replay.scenario import update_lock, verify_lock
        p = ROOT / "opus-loan-replay" / "scenarios" / "dp2_baseline.yaml"
        if a.action == "lock-verify":
            verify_lock(p); print("baseline lock OK"); return 0
        print(update_lock(p, a.reason)); return 0
    if a.cmd == "list":
        pkgalias.register_all()
        from integrity.mock_policies import POLICY_NAMES
        from loan_replay.mock_policies import POLICIES
        print("loan policies:", ", ".join(POLICIES))
        print("integrity policies:", ", ".join(POLICY_NAMES))
        print("integrity scenarios:", ", ".join(p.stem for p in sorted((ROOT / "research-integrity" / "scenarios").glob("*.yaml"))))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
