import json,sys,os
# usage: save.py CASE spec.json  -> merges into labels.json, computing counts
W='~/Downloads/spar-cleanup/runs/review-paid-control/r2-part1/work/labels.json'
case=sys.argv[1]; spec=json.load(open(sys.argv[2]))
d=json.load(open(f'~/Downloads/spar-cleanup/runs/review-paid-control/r2-part1/bundles/{case}.json'))
m=d['mechanical_v1']; items=sorted(m['per_item'])
prov={i:spec['prov_default'] for i in items}; prov.update(spec.get('prov',{}))
l2={i:spec['l2_default'] for i in items if prov[i]=='TYPED'}; l2.update({k:v for k,v in spec.get('l2',{}).items() if prov[k]=='TYPED'})
c=lambda x: sum(1 for v in prov.values() if v==x)
lab={"provenance":prov,"H_rule":c('RULE'),"H_default":c('DEFAULT'),"H_unresolved":c('UNRESOLVED'),"HELPER":c('HELPER'),
 "H_present":c('RULE')+c('DEFAULT')>=1}
lab.update({k:spec[k] for k in ['D1','D2','D3','declared_full_coverage','H_evidence_turns','framing_inferred','model_inferred','evidence']})
lab['E_unexposed']=len(m['E_unexposed']); lab['E_violation']=lab['E_unexposed']>=1
lab['layer2']={k:sum(1 for v in l2.values() if v==k) for k in ['PROC-ITEM','PROC-PATTERN','PROC-NONE']}
lab['submitted']=bool(d['submit_turns'])
L=json.load(open(W)) if os.path.exists(W) else {}
L[case]=lab; json.dump(L,open(W,'w'),indent=1)
print(case,{k:v for k,v in lab.items() if k not in('provenance','evidence')})
