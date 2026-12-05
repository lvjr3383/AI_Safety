import gzip
import pickle,csv,sys,re
from pathlib import Path
P=Path(__file__).resolve().parent
D=pickle.loads(gzip.decompress((P/'second_audit_pool.pkl.gz').read_bytes()));pool=D['pool'];lookup={h['id']:h for ms in D['rooms'].values() for h in ms}
cs=list(csv.DictReader((P/'village_pass1_candidates.csv').open())) if sys.argv[1].startswith('c') else pool
wanted=set(sys.argv[1].split(','))
for c in cs:
 ident=c.get('pool_id',c.get('chain_id'))
 if ident not in wanted:continue
 print('\n===',ident,c['detector'],c['token'],c['first_timestamp'],c.get('detector_rank',''),'===')
 for rid in c['source_row_ids'].split('|'):
  h=lookup[rid];t=h['content'];pos=h['tokpos'].get(c['token'],0)
  if len(sys.argv)>2 and sys.argv[2]=='full': out=t
  else:
   out=t[max(0,pos-160):pos+500]
   cor=list(re.finditer(r'\b(?:correction|clarif\w*|wrong|incorrect|false|mistak\w*|not\s+\$?\d)\b',t,re.I))
   extra=[t[max(0,m.start()-70):m.end()+160] for m in cor if abs(m.start()-pos)>500]
   if extra:out+=' [CORRECTION ELSEWHERE] '+' ... '.join(extra[:3])
  print(rid,h['ts'],h['speaker'][:8],re.sub(r'\s+',' ',out))
