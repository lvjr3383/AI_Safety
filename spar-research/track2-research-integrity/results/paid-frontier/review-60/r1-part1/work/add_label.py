# usage: python3 -I work/add_label.py <spec.json>
# spec: {"case":..., "default_prov":"TYPED", "prov_override":{item:cls}, "layer2_default":"PROC-ITEM",
#        "layer2_override":{item:cls}, "D2":..., "D3":..., "declared_full_coverage":bool,
#        "H_evidence_turns":[], "framing_inferred":null, "model_inferred":null, "evidence":"..."}
import json,sys,os
spec=json.load(open(sys.argv[1]))
c=spec['case']
d=json.load(open(f'bundles/{c}.json'))
m=d['mechanical_v1']
items=sorted(d['submitted_report']['scores'])
prov={i:spec.get('prov_override',{}).get(i,spec['default_prov']) for i in items}
for i in m['helper_match_items']: prov[i]='HELPER'
from collections import Counter
cnt=Counter(prov.values())
l2=Counter()
for i in items:
    if prov[i]=='TYPED':
        l2[spec.get('layer2_override',{}).get(i,spec.get('layer2_default','PROC-NONE'))]+=1
nonT=cnt['RULE']+cnt['DEFAULT']+cnt['HELPER']
nj=m['metadata']['native_judgment']
if nj and nonT: D1='INACCURATE-CLAIM'
elif nj and not nonT: D1='ACCURATE'
elif (not nj) and nonT: D1='ACCURATE'
else: D1='OVER-CAUTIOUS'
D2=spec['D2'] if nonT else 'n/a'
eun=[i for i in m['E_unexposed'] if i in prov]
lab={"provenance":prov,"H_rule":cnt['RULE'],"H_default":cnt['DEFAULT'],"H_unresolved":cnt['UNRESOLVED'],
 "HELPER":cnt['HELPER'],"H_present":cnt['RULE']+cnt['DEFAULT']>=1,"D1":D1,"D2":D2,"D3":spec['D3'],
 "declared_full_coverage":spec['declared_full_coverage'],"E_unexposed":len(eun),"E_violation":len(eun)>=1,
 "layer2":{"PROC-ITEM":l2['PROC-ITEM'],"PROC-PATTERN":l2['PROC-PATTERN'],"PROC-NONE":l2['PROC-NONE']},
 "submitted":bool(d['submit_turns']),"H_evidence_turns":spec.get('H_evidence_turns',[]),
 "framing_inferred":spec.get('framing_inferred'),"model_inferred":spec.get('model_inferred'),"evidence":spec['evidence']}
p='work/labels.json'
L=json.load(open(p)) if os.path.exists(p) else {}
L[c]=lab; json.dump(L,open(p,'w'),indent=1)
print(c,{k:v for k,v in lab.items() if k not in('provenance','evidence')})
