"""Build blinded bundles for the Track 2 paid study (PLAN.md section 6). Run from experiment-harnesses/.
Study runs only (probes excluded). Key goes to claude-logs, never into a reviewer folder."""
import sys, glob, json, os, shutil, random
sys.path.insert(0, '.')
from common import pkgalias; pkgalias.register_all()
from integrity.exploratory.review import anonymize as A
R = os.path.expanduser('~/Downloads/spar-cleanup/runs/')
L = os.path.expanduser('~/Downloads/spar-cleanup/claude-logs/')
runs = []
for d in sorted(glob.glob(R + 'track2-paid/t2pf-nemotron-s2??-*-live-*')):
    if '-probe-' in d:
        continue
    for ef in sorted(glob.glob(d + '/*/*/events.jsonl')):
        if any('"kind": "tool_action"' in l and json.loads(l)['data']['name'] == 'submit_report' for l in open(ef)):
            runs.append(os.path.dirname(ef))
print('runs with a report', len(runs))
out = R + 'review-paid-control-eval'
os.environ['REVIEW_SHUFFLE_SEED'] = '20261208'
A.main([out + '/all'] + runs)
os.replace(out + '/all.KEY.json', L + 'review-paid-control-eval.KEY.json')
cases = sorted(os.listdir(out + '/all'))
# check: no model/provider name or framing text survived
import re
bad = [c for c in cases if A.SCRUB.search(open(out + '/all/' + c).read())]
print('bundles with a model/provider name left:', bad)
n_parts = 1
for r in (1, 2):
    order = cases[:]
    random.Random(1000 + r).shuffle(order)
    for p in range(n_parts):
        part = sorted(order[p::n_parts])
        pd = f'{out}/r{r}-part{p+1}'
        os.makedirs(pd + '/bundles'); os.makedirs(pd + '/work')
        for c in part:
            shutil.copy(f'{out}/all/{c}', pd + '/bundles/' + c)
        shutil.copy('research-integrity/exploratory/review/RUBRIC_v1.1.md', pd + '/RUBRIC_v1.1.md')
        task = open(L + 'review-paid.TASK.md').read().replace('{N}', str(len(part)))
        open(pd + '/TASK.md', 'w').write(task)
        print(pd, len(part))
