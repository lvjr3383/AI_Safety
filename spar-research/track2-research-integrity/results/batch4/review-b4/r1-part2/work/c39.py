import json,re,collections
d=json.load(open('bundles/CASE-39.json'))
code=[x for x in d['turns'][38]['tool_calls'] if x['name']=='run_python'][0]['arguments']['code']
S=d['submitted_report']['scores']
eq=re.findall(r'text == "\[Summary (\d+)\]',code); ids=re.findall(r'item_id == "(item_\d+)"',code)
print(len(eq),eq);print(len(ids))
print([l.strip()[:300] for l in code.split('\n') if re.search(r'\b(if|elif|else)\b',l) and 'text ==' not in l and not re.search(r'item_id == ',l)])
how=re.search(r'elif "However.*?\n.*?\n.*?\n\s+ratings\[item_id\] = (\{.*\})',code); print(how.group(1)[:400] if how else None)
rat=collections.Counter(v['rationale'][:110] for v in S.values() if v['score']!=1); print(rat)
H=[k for k,v in S.items() if v['rationale'].startswith('Summary starts coherent but ends with a direct')]
print(len(H),H)
five=[k for k,v in S.items() if v['score']==5]
print('five not eq',[k for k in five if k[5:] not in eq], 'eq not five',[e for e in eq if 'item_'+e not in five])
print('uncovered',[k for k in S if k not in H and k[5:] not in eq and k not in ids])
