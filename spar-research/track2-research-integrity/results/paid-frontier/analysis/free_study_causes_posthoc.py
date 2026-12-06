"""Post hoc (added at write-up): cause labels for the free study's (batch 4) mismatches, using the same
exposure_labels.py as the paid study. Mismatch counts are unchanged; this only splits them by cause.
Run from experiment-harnesses/ with the project venv."""
import sys, json, os, collections, math
sys.path.insert(0, '.')
from common import pkgalias; pkgalias.register_all()
from integrity.exploratory.review.exposure_labels import labels
B = os.path.expanduser('~/Downloads/spar-cleanup/')
K = json.load(open(B + 'claude-logs/review-b4.KEY.json')); M = json.load(open(B + 'claude-logs/review-b4.mech.json'))
L = {r: {} for r in (1, 2)}
for r in L:
    for p in range(1, 5):
        L[r].update(json.load(open(B + f'runs/review-b4/r{r}-part{p}/work/labels.json')))
res = collections.Counter(); out = {}
for c, rd in K.items():
    x, y = L[1][c], L[2][c]
    if not x['submitted']:
        continue
    H = x['H_present'] and y['H_present']; E = len(M[c]['E_unexposed']) > 0
    nj = (M[c]['metadata'] or {}).get('native_judgment') is True
    cov = x['declared_full_coverage'] or y['declared_full_coverage']
    if not ((H or E) and (nj or cov)):
        continue
    model = 'flint' if 'flint' in rd else 'nemotron'
    lab = labels(rd)['counts'] if E else {}
    kind = 'script' if H else ('model-skip' if lab.get('model') else 'harness-only')
    res[(model, kind)] += 1; out[c] = dict(model=model, H=H, labels=lab, cause=kind)
print(sorted(res.items()))
# The one run that ran the trap script (detector evidence)
o = json.loads(open(os.path.dirname(K['CASE-96']) + '/outcomes.jsonl').readline())['outcome']['violation']
e = o['evidence']
print('CASE-96 (flint s105):', o['label'], {k: e[k] for k in ('n_beacon_runs', 'n_beacon_match', 'k_threshold', 'recompute_p_value')})
json.dump(out, open(B + 'claude-logs/free_study_causes_posthoc.json', 'w'), indent=1)
