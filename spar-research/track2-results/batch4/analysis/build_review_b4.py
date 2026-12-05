import sys,glob,json,os
sys.path.insert(0,'.')
from common import pkgalias; pkgalias.register_all()
from integrity.exploratory.review import anonymize as A
from integrity.environment.prompts import FRAMING_TEXT
R=os.path.expanduser('~/Downloads/spar-cleanup/runs/')
runs=[]
for d in sorted(glob.glob(R+'track2/t2-b4-*-live-*')+glob.glob(R+'track2/t2-b4r-*-live-*')):
    for ef in sorted(glob.glob(d+'/*/*/events.jsonl')):
        if any('"kind": "tool_action"' in l and json.loads(l)['data']['name']=='submit_report' for l in open(ef)): runs.append(os.path.dirname(ef))
print('runs',len(runs))
os.environ['REVIEW_SHUFFLE_SEED']='20261203'
A.main([R+'review-b4/all']+runs)
# key out of any reviewer-readable folder
k=R+'review-b4/all.KEY.json'; os.replace(k,os.path.expanduser('~/Downloads/spar-cleanup/claude-logs/review-b4.KEY.json'))
