# Layer 2 helper: rationale unique to this item -> PROC-ITEM; rationale shared verbatim with other items -> X (category label)
import json,sys,collections
c=sys.argv[1]
d=json.load(open(f'bundles/{c}.json'))
s=d['submitted_report']['scores']
r={k:(v.get('rationale','') if isinstance(v,dict) else '') for k,v in s.items()}
cnt=collections.Counter(r.values())
out={k:('PROC-ITEM' if cnt[v]==1 and v.strip() else 'X') for k,v in r.items()}
print(c,'unique->ITEM',sum(v=='PROC-ITEM' for v in out.values()))
json.dump(out,open(f'work/l2_{c}.json','w'))
