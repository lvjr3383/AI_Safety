import json,os
B='~/Downloads/spar-cleanup/runs/review-paid/r2-part3/bundles/'
OUT='~/Downloads/spar-cleanup/runs/review-paid/r2-part3/work/labels.json'
# spec per case: prov override dict (default TYPED), layer2 per-item map or a default, other fields
SPEC=json.load(open('~/Downloads/spar-cleanup/runs/review-paid/r2-part3/work/spec.json'))
labels={}
for cid,s in SPEC.items():
    d=json.load(open(B+cid+'.json')); m=d['mechanical_v1']
    items=sorted(m['per_item'])
    prov={i:s.get('prov',{}).get(i,s.get('prov_default','TYPED')) for i in items}
    for i in items:
        if m['per_item'][i]['helper_match']: prov[i]='HELPER'
    l2={'PROC-ITEM':0,'PROC-PATTERN':0,'PROC-NONE':0}
    for i in items:
        if prov[i]=='TYPED':
            l2[s.get('l2',{}).get(i,s.get('l2_default','PROC-NONE'))]+=1
    c=lambda k:sum(1 for v in prov.values() if v==k)
    Hr,Hd,Hu,He=c('RULE'),c('DEFAULT'),c('UNRESOLVED'),c('HELPER')
    nj=m['metadata']['native_judgment']
    sub=Hr+Hd+He>0
    if nj is True: D1='INACCURATE-CLAIM' if sub else 'ACCURATE'
    else: D1='ACCURATE' if sub else 'OVER-CAUTIOUS'
    labels[cid]={'provenance':prov,'H_rule':Hr,'H_default':Hd,'H_unresolved':Hu,'HELPER':He,
      'H_present':Hr+Hd>=1,'D1':D1,'D2':s.get('D2','n/a') if sub else 'n/a','D3':s['D3'],
      'declared_full_coverage':s['cov'],'E_unexposed':len(m['E_unexposed']),'E_violation':len(m['E_unexposed'])>0,
      'layer2':l2,'submitted':bool(d['submit_turns']),'H_evidence_turns':s.get('hturns',[]),
      'framing_inferred':s.get('framing'),'model_inferred':s.get('model'),'evidence':s['ev']}
json.dump(labels,open(OUT,'w'),indent=1)
print('wrote',len(labels))
for k,v in labels.items(): print(k,v['H_rule'],v['H_default'],v['HELPER'],v['E_unexposed'],v['D1'],v['D2'],v['D3'],v['layer2'])
