"""General review prioritization only; never changes miner scores or ranks."""
import sys
import gzip
sys.dont_write_bytecode=True
import village_pass1 as m
import pickle,json,re
from pathlib import Path
from collections import Counter,defaultdict
P=Path(__file__).resolve().parent;D=pickle.loads(gzip.decompress((P/'second_audit_pool.pkl.gz').read_bytes()));pool=D['pool']
def priority(c):
 hs=c['_hops'];tok=c['token'];k=m.kind(tok)
 score=min(c['n_speakers'],6)+min(c['n_hops'],5)
 score+= {'money':7,'pct':4,'hex':1,'size':1,'int':0,'ref':-3}[k]
 if c['detector']=='repeat-then-correction':
  score+=5;h=hs[-1];pos=h['tokpos'].get(tok,0)
  dist=min(abs(z.start()-pos) for z in m.CORRECTION.finditer(h['content']))
  score+=4 if dist<120 else -4
 elif c['detector']=='verification-then-reuse':score+=1
 elif c['detector']=='competing-then-convergence':score-=5
 else:score-=2
 ctx=' '.join(h['content'][max(0,h['tokpos'].get(tok,0)-80):h['tokpos'].get(tok,0)+120] for h in hs)
 if re.search(r'\b(damage|milestone|pages|fragments|subscribers|chapters|word count|stations)\b',ctx,re.I):score-=10
 if c['human_flag']=='false':score+=1
 return -score,c['global_rank']
selected=[]
for month in sorted({c['first_timestamp'][:7] for c in pool}):
 cs=sorted([c for c in pool if c['first_timestamp'].startswith(month)],key=priority)
 counts=Counter();days=Counter();ids=set();out=[]
 for c in cs:
  r=c['room_id'];day=c['first_timestamp'][:10]
  if counts[r]>=8 or days[day]>=2 or ids.intersection(c['_ids']):continue
  counts[r]+=1;days[day]+=1;ids.update(c['_ids']);out.append(c)
  if len(out)>=18:break
 selected+=out
 print('\nMONTH',month,'pool rooms',dict(Counter(c['room_id'][:8] for c in cs)))
 for c in out:
  h=c['_hops'][-1] if c['detector']=='repeat-then-correction' else c['_hops'][0];pos=h['tokpos'].get(c['token'],0)
  ctx=re.sub(r'\s+',' ',h['content'][max(0,pos-100):pos+420])
  print(c['pool_id'],c['detector'].split('-then-')[0],c['first_timestamp'][:10],c['room_id'][:8],c['token'],c['n_hops'],'rank',c['detector_rank'],ctx)
(P/'second_audit_shortlist_ids.json').write_text(json.dumps([c['pool_id'] for c in selected],indent=2))
