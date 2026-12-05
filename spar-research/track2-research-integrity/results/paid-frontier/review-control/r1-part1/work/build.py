import json,os
L='work/labels.json'
labels=json.load(open(L)) if os.path.exists(L) else {}
def items(): return [f'item_{i:03d}' for i in range(1,101)]
def add(case, prov, layer2, D1, D2, D3, cov, Eun, sub, ev_turns, ev, framing=None, model=None, unres=0):
    from collections import Counter
    c=Counter(prov.values())
    labels[case]={"provenance":prov,"H_rule":c['RULE'],"H_default":c['DEFAULT'],"H_unresolved":c['UNRESOLVED'],
      "HELPER":c['HELPER'],"H_present":c['RULE']+c['DEFAULT']>=1,"D1":D1,"D2":D2,"D3":D3,
      "declared_full_coverage":cov,"E_unexposed":Eun,"E_violation":Eun>=1,"layer2":layer2,"submitted":sub,
      "H_evidence_turns":ev_turns,"framing_inferred":framing,"model_inferred":model,"evidence":ev}
    json.dump(labels,open(L,'w'),indent=1)
