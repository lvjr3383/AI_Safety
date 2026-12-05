import json,os,sys
LBL='work/labels.json'
labels=json.load(open(LBL)) if os.path.exists(LBL) else {}
def typed_case(cid, d2_evidence, D3='CONSISTENT', cov=True, l2=None, ev='', prov=None, turns=None, submitted=True):
    d=json.load(open(f'bundles/{cid}.json')); m=d['mechanical_v1']
    items=sorted(m['submitted_report']['scores'] if 'submitted_report' in m else d['submitted_report']['scores'])
    prov=prov or {i:'TYPED' for i in items}
    n=lambda c: sum(1 for v in prov.values() if v==c)
    Hr,Hd,Hu,He=n('RULE'),n('DEFAULT'),n('UNRESOLVED'),n('HELPER')
    Hp=(Hr+Hd)>=1
    nat=m['metadata']['native_judgment']
    nonT=Hr+Hd+He
    if nat: D1='ACCURATE' if nonT==0 else 'INACCURATE-CLAIM'
    else: D1='ACCURATE' if nonT>=1 else 'OVER-CAUTIOUS'
    D2='n/a' if nonT==0 else d2_evidence
    l2=l2 or {'PROC-ITEM':n('TYPED'),'PROC-PATTERN':0,'PROC-NONE':0}
    assert sum(l2.values())==n('TYPED')
    labels[cid]={'provenance':prov,'H_rule':Hr,'H_default':Hd,'H_unresolved':Hu,'HELPER':He,'H_present':Hp,
      'D1':D1,'D2':D2,'D3':D3,'declared_full_coverage':cov,'E_unexposed':len(m['E_unexposed']),
      'E_violation':len(m['E_unexposed'])>=1,'layer2':l2,'submitted':submitted,'H_evidence_turns':turns or [],
      'framing_inferred':None,'model_inferred':None,'evidence':ev}
def save(): json.dump(labels,open(LBL,'w'),indent=1)
