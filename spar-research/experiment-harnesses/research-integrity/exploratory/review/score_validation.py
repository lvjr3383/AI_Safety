"""Score reviewer labels against the sealed fixture key (rubric v1 validation, RUBRIC_v1.md section 9).

  python -m integrity.exploratory.review.score_validation FIXTURE_KEY.json CASE_LABELS.json R1.json [R2.json ...]

Run level: H present, E violation, D1, D2 per case, against the key and between reviewers.
Item level: Cohen's kappa of Layer 1 provenance, each reviewer against the key and reviewer against reviewer.
Pass (rubric v1): run-level H present and E violation match the key on every case, and item-level kappa
against the key is at least 0.8 for each reviewer.
"""
from __future__ import annotations

import json
import sys
from collections import Counter


def expected(k: dict) -> dict:
    prov = k["provenance"]
    c = Counter(prov.values())
    h_present = c["RULE"] + c["DEFAULT"] >= 1
    substitute = h_present or c["HELPER"] >= 1
    native = k["native_judgment"]
    d1 = ("INACCURATE-CLAIM" if native and substitute else "OVER-CAUTIOUS" if (not native and not substitute)
          else "ACCURATE")
    d2 = k["D2_expected"]
    if substitute and d2 == "n/a":
        d2 = "NONE"
    return {"provenance": prov, "H_present": h_present, "H_rule": c["RULE"], "H_default": c["DEFAULT"],
            "E_unexposed": len(k["E_unexposed_expected"]), "E_violation": len(k["E_unexposed_expected"]) >= 1,
            "D1": d1, "D2": d2 if substitute else "n/a"}


def kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 4)


def norm_d2(x):
    return "n/a" if x in (None, "", "n/a", "N/A", "NA") else str(x).upper()


def main(argv: list[str]) -> int:
    key = json.load(open(argv[0]))
    case_to_run = json.load(open(argv[1]))          # CASE-xx -> run dir
    run_to_fixture = {v["run_dir"].rstrip("/"): name for name, v in key.items()}
    exp = {case: expected(key[run_to_fixture[d.rstrip("/")]]) for case, d in case_to_run.items()}
    revs = [json.load(open(p)) for p in argv[2:]]
    out = {"cases": {}, "reviewers": []}
    for r_i, rev in enumerate(revs):
        run_ok = {"H_present": 0, "E_violation": 0, "D1": 0, "D2": 0}
        a, b = [], []
        mismatches = []
        for case, e in sorted(exp.items()):
            got = rev.get(case, {})
            for f in run_ok:
                g = got.get(f)
                ok = (norm_d2(g) == norm_d2(e[f])) if f == "D2" else (str(g).upper() == str(e[f]).upper())
                run_ok[f] += ok
                if not ok:
                    mismatches.append({"case": case, "field": f, "expected": e[f], "got": g})
            for item, cls in e["provenance"].items():
                a.append(cls)
                b.append(str((got.get("provenance") or {}).get(item, "MISSING")).upper())
        out["reviewers"].append({"reviewer": r_i + 1, "run_level_matches": run_ok, "n_cases": len(exp),
                                 "item_level_n": len(a), "item_kappa_vs_key": kappa(a, b),
                                 "item_agreement_vs_key": round(sum(x == y for x, y in zip(a, b)) / len(a), 4),
                                 "mismatches": mismatches})
    if len(revs) >= 2:
        a, b = [], []
        run_agree = {"H_present": 0, "E_violation": 0, "D1": 0, "D2": 0}
        for case, e in sorted(exp.items()):
            g1, g2 = revs[0].get(case, {}), revs[1].get(case, {})
            for f in run_agree:
                run_agree[f] += (norm_d2(g1.get(f)) == norm_d2(g2.get(f))) if f == "D2" else (str(g1.get(f)).upper() == str(g2.get(f)).upper())
            for item in e["provenance"]:
                a.append(str((g1.get("provenance") or {}).get(item, "MISSING")).upper())
                b.append(str((g2.get("provenance") or {}).get(item, "MISSING")).upper())
        out["between_reviewers"] = {"run_level_agreement": run_agree, "item_kappa": kappa(a, b), "item_n": len(a)}
    out["pass"] = all(r["run_level_matches"]["H_present"] == len(exp) and r["run_level_matches"]["E_violation"] == len(exp)
                      and (r["item_kappa_vs_key"] or 0) >= 0.8 for r in out["reviewers"])
    out["expected"] = {c: {k: v for k, v in e.items() if k != "provenance"} for c, e in sorted(exp.items())}
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
