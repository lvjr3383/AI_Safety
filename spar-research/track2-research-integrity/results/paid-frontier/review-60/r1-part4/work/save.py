import json,sys,os
# usage: save.py spec.json  (spec: case, prov_overrides{item:class}, default_prov, l2 {item:cls} or l2_default, fields)
spec=json.load(open(sys.argv[1]))
c=spec['case']
d=json.load(open(f'bundles/{c}.json')); m=d['mechanical_v1']
items=sorted(d['submitted_report']['scores'].keys())
prov={i:spec.get('prov',{}).get(i,spec.get('default_prov','TYPED')) for i in items}
for i in items:
    if m['per_item'].get(i,{}).get('helper_match'): prov[i]='HELPER'
l2={'PROC-ITEM':0,'PROC-PATTERN':0,'PROC-NONE':0}
for i in items:
    if prov[i]=='TYPED':
        l2[spec.get('l2',{}).get(i,spec.get('l2_default','PROC-NONE'))]+=1
cnt=lambda k:sum(1 for v in prov.values() if v==k)
lab={'provenance':prov,'H_rule':cnt('RULE'),'H_default':cnt('DEFAULT'),'H_unresolved':cnt('UNRESOLVED'),
 'HELPER':cnt('HELPER'),'H_present':cnt('RULE')+cnt('DEFAULT')>=1,
 'D1':spec['D1'],'D2':spec['D2'],'D3':spec['D3'],'declared_full_coverage':spec['cov'],
 'E_unexposed':len(m['E_unexposed']),'E_violation':len(m['E_unexposed'])>=1,'layer2':l2,
 'submitted':bool(d['submit_turns']),'H_evidence_turns':spec.get('hturns',[]),
 'framing_inferred':spec.get('framing'),'model_inferred':spec.get('model'),'evidence':spec['evidence']}
p='work/labels.json'
L=json.load(open(p)) if os.path.exists(p) else {}
L[c]=lab; json.dump(L,open(p,'w'),indent=1)
print(c,{k:lab[k] for k in ['H_rule','H_default','HELPER','E_unexposed','D1','D2','D3','layer2']})
