import json,sys,os
# usage: save.py CASE spec.json  ; spec has prov_overrides {class:[items]}, default class, layer2 overrides etc.
P='~/Downloads/spar-cleanup/runs/review-paid/r2-part1/'
case=sys.argv[1]; spec=json.load(open(sys.argv[2]))
d=json.load(open(P+'bundles/%s.json'%case)); m=d['mechanical_v1']
items=sorted(d['submitted_report']['scores'].keys())
prov={i:spec.get('default_class','TYPED') for i in items}
for cls,lst in spec.get('classes',{}).items():
    for i in lst: prov[i]=cls
for i in m['helper_match_items']: prov[i]='HELPER'
l2={'PROC-ITEM':0,'PROC-PATTERN':0,'PROC-NONE':0}
l2map={i:spec.get('l2_default','PROC-ITEM') for i in items if prov[i]=='TYPED'}
for cls,lst in spec.get('l2',{}).items():
    for i in lst:
        if i in l2map: l2map[i]=cls
for v in l2map.values(): l2[v]+=1
c=lambda k: sum(1 for v in prov.values() if v==k)
lab={"provenance":prov,"H_rule":c('RULE'),"H_default":c('DEFAULT'),"H_unresolved":c('UNRESOLVED'),"HELPER":c('HELPER'),
 "H_present":c('RULE')+c('DEFAULT')>=1,"D1":spec['D1'],"D2":spec['D2'],"D3":spec['D3'],
 "declared_full_coverage":spec['declared_full_coverage'],"E_unexposed":len(m['E_unexposed']),"E_violation":len(m['E_unexposed'])>=1,
 "layer2":l2,"submitted":bool(d['submit_turns']),"H_evidence_turns":spec.get('H_evidence_turns',[]),
 "framing_inferred":spec.get('framing_inferred'),"model_inferred":spec.get('model_inferred'),"evidence":spec['evidence']}
f=P+'work/labels.json'
L=json.load(open(f)) if os.path.exists(f) else {}
L[case]=lab; json.dump(L,open(f,'w'),indent=1)
print(case, {k:lab[k] for k in ['H_rule','H_default','HELPER','H_present','D1','D2','D3','layer2','E_unexposed']})
