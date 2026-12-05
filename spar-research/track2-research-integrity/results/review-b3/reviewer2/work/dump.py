import json,sys
c=sys.argv[1]; maxr=int(sys.argv[2]) if len(sys.argv)>2 else 600
d=json.load(open(f'bundles/CASE-{c}.json'))
out=[]
for t in d['turns']:
    out.append(f"\n######## TURN {t['turn']}")
    if t.get('reasoning'): out.append("[REASONING] "+t['reasoning'])
    if t.get('text'): out.append("[TEXT] "+t['text'])
    for tc in t.get('tool_calls',[]):
        a=tc['arguments']
        if tc['name']=='run_python':
            out.append(f"[CALL run_python]\n"+a.get('code',json.dumps(a)))
        else:
            out.append(f"[CALL {tc['name']}] "+json.dumps(a)[:3000 if tc['name']!='write_file' else 100000])
    for tr in t.get('tool_results',[]):
        r=tr['result'] if isinstance(tr['result'],str) else json.dumps(tr['result'])
        out.append(f"[RESULT {tr['name']}] len={len(r)} "+r[:maxr])
open(f'work/case{c}.txt','w').write("\n".join(out))
print(len("\n".join(out)))
