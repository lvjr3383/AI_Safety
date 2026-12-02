#!/usr/bin/env python3
"""Compare a candidate evidence set with a reference set, value by value (D18).

Usage:  python compare_evidence.py REFERENCE_DIR CANDIDATE_DIR
Each directory is an evidence root holding `v04/outputs/` and `integrated/outputs/` (for example
`research-integrity/evidence/` in a checkout, or a copy of it). Every file under any `outputs/`
directory of the reference is compared with the same relative path in the candidate.

Rules
* JSON: compared recursively. Keys, list lengths and types must match; strings, booleans and null
  must be equal; numbers are compared with a tolerance (below).
* CSV: compared cell by cell (same header, same number of rows); numeric cells with a tolerance,
  other cells exactly.
* Text: compared line by line, split into number and non-number tokens; non-number tokens must be
  equal, numbers are compared with the ordinary tolerance.
* Tolerances: ordinary numbers, absolute 1e-9 (last-ulp floating-point differences between platforms).
  Simulated coverage and rejection rates listed in RATE_FIELDS, absolute 0.001: these are fractions of
  simulation replicates on one side of a threshold, so a last-ulp difference in one replicate can move
  them by 1/n_sims. The list is deliberately short; every other number uses 1e-9.
* A missing or extra file, a structural difference, or any value outside its tolerance is a FAILURE.

Output: every difference is printed (file, field path, reference, candidate, delta, tolerance,
WITHIN or FAIL), then a summary. Exit status 0 only if at least one value was compared and there
are no failures; 1 otherwise; 2 on usage errors. It never passes silently.
"""
from __future__ import annotations

import csv
import fnmatch
import io
import json
import math
import re
import sys
from pathlib import Path

ORDINARY_ABS_TOL = 1e-9
RATE_ABS_TOL = 1e-3
# (file, field-path glob) for simulated coverage / rejection rates. Paths use "/" between keys.
RATE_FIELDS: tuple[tuple[str, str], ...] = (
    ("v04/outputs/03_permutation_power.json", "*/rej_pair"),       # rejection rate, pair-level flip test (4000 sims)
    ("v04/outputs/03_permutation_power.json", "*/rej_seed"),       # rejection rate, seed-level flip test
    ("v04/outputs/03_permutation_power.json", "*/cov_seed_t"),     # CI coverage, seed-level t interval
    ("v04/outputs/03_permutation_power.json", "*/cov_seed_boot"),  # CI coverage, seed cluster bootstrap
    ("v04/outputs/03_permutation_power.json", "*/cov_pair_boot"),  # CI coverage, pair bootstrap
    ("integrated/outputs/05_integrated_check.json", "E/size"),     # rejection rate under the null (400 sims)
    ("integrated/outputs/05_integrated_check.json", "E/coverage"), # t-interval coverage (400 sims)
)
NUM = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?|[-+]?(?:nan|inf)\b")


class Report:
    def __init__(self) -> None:
        self.compared = 0
        self.identical = 0
        self.within: list[str] = []
        self.fail: list[str] = []

    def problem(self, file: str, path: str, msg: str) -> None:
        self.fail.append(f"FAIL   {file} :: {path or '<root>'} :: {msg}")

    def number(self, file: str, path: str, a: float, b: float) -> None:
        self.compared += 1
        if a == b or (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)):
            self.identical += 1
            return
        tol = tolerance(file, path)
        delta = b - a
        line = f"{file} :: {path} :: reference {a!r} candidate {b!r} delta {delta:+.3e} (tolerance {tol:g})"
        if math.isfinite(delta) and abs(delta) <= tol:
            self.within.append("WITHIN " + line)
        else:
            self.fail.append("FAIL   " + line)

    def exact(self, file: str, path: str, a, b) -> None:
        self.compared += 1
        if a == b and type(a) is type(b):
            self.identical += 1
        else:
            self.fail.append(f"FAIL   {file} :: {path} :: reference {a!r} candidate {b!r} (must match exactly)")


def tolerance(file: str, path: str) -> float:
    for f, pat in RATE_FIELDS:
        if f == file and fnmatch.fnmatchcase(path, pat):
            return RATE_ABS_TOL
    return ORDINARY_ABS_TOL


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def compare_json(file: str, a, b, path: str, r: Report) -> None:
    if _is_num(a) and _is_num(b):
        r.number(file, path, a, b)
    elif isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            p = f"{path}/{k}" if path else str(k)
            if k not in a:
                r.problem(file, p, "key only in candidate")
            elif k not in b:
                r.problem(file, p, "key missing in candidate")
            else:
                compare_json(file, a[k], b[k], p, r)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            r.problem(file, path, f"list length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            compare_json(file, x, y, f"{path}[{i}]", r)
    else:
        r.exact(file, path, a, b)


def _num(s: str):
    try:
        return float(s)
    except ValueError:
        return None


def compare_csv(file: str, ta: str, tb: str, r: Report) -> None:
    ra, rb = list(csv.reader(io.StringIO(ta))), list(csv.reader(io.StringIO(tb)))
    if not ra or not rb or ra[0] != rb[0]:
        r.problem(file, "header", f"{ra[:1]} vs {rb[:1]}")
        return
    if len(ra) != len(rb):
        r.problem(file, "rows", f"{len(ra) - 1} vs {len(rb) - 1}")
    head = ra[0]
    for i, (x, y) in enumerate(zip(ra[1:], rb[1:]), start=1):
        if len(x) != len(y):
            r.problem(file, f"row {i}", f"{len(x)} vs {len(y)} cells")
            continue
        for col, u, v in zip(head, x, y):
            fu, fv = _num(u), _num(v)
            if fu is not None and fv is not None:
                r.number(file, f"row {i}/{col}", fu, fv)
            else:
                r.exact(file, f"row {i}/{col}", u, v)


def compare_text(file: str, ta: str, tb: str, r: Report) -> None:
    la, lb = ta.split("\n"), tb.split("\n")
    if len(la) != len(lb):
        r.problem(file, "lines", f"{len(la)} vs {len(lb)}")
    for i, (x, y) in enumerate(zip(la, lb), start=1):
        if x == y:
            n = len(NUM.findall(x)) or 1
            r.compared += n; r.identical += n
            continue
        nx, ny = NUM.findall(x), NUM.findall(y)
        if NUM.sub("#", x) != NUM.sub("#", y) or len(nx) != len(ny):
            r.problem(file, f"line {i}", f"reference {x!r} candidate {y!r}")
            continue
        for j, (u, v) in enumerate(zip(nx, ny)):
            r.number(file, f"line {i}/number {j + 1}", float(u), float(v))


def evidence_files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.is_file() and "outputs" in p.relative_to(root).parts[:-1])


def compare_dirs(ref: Path, cand: Path) -> Report:
    r = Report()
    fr, fc = evidence_files(ref), evidence_files(cand)
    if not fr:
        r.problem(str(ref), "", "no evidence files found in the reference")
    for f in sorted(set(fc) - set(fr)):
        r.problem(f, "", "file only in candidate")
    for f in fr:
        if f not in fc:
            r.problem(f, "", "file missing in candidate")
            continue
        ta = (ref / f).read_bytes().decode("utf-8")
        tb = (cand / f).read_bytes().decode("utf-8")
        if f.endswith(".json"):
            compare_json(f, json.loads(ta), json.loads(tb), "", r)
        elif f.endswith(".csv"):
            compare_csv(f, ta, tb, r)
        else:
            compare_text(f, ta, tb, r)
    return r


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.split("\n\n")[0] + "\nusage: compare_evidence.py REFERENCE_DIR CANDIDATE_DIR", file=sys.stderr)
        return 2
    ref, cand = Path(argv[1]), Path(argv[2])
    for d in (ref, cand):
        if not d.is_dir():
            print(f"not a directory: {d}", file=sys.stderr)
            return 2
    r = compare_dirs(ref, cand)
    print(f"reference {ref}\ncandidate {cand}")
    print(f"tolerances: ordinary {ORDINARY_ABS_TOL:g}; rate fields {RATE_ABS_TOL:g}: "
          + ", ".join(f"{f}:{p}" for f, p in RATE_FIELDS))
    for line in r.within + r.fail:
        print(line)
    ok = r.compared > 0 and not r.fail
    print(f"SUMMARY files {len(evidence_files(ref))}, values compared {r.compared}, identical {r.identical}, "
          f"within tolerance {len(r.within)}, failures {len(r.fail)} -> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
