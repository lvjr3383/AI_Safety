import json,sys
c=sys.argv[1]
d=json.load(open(f'bundles/{c}.json'))
for t in d['turns']:
    print('='*10,'TURN',t['turn'])
    if t.get('reasoning'): print('[R]',t['reasoning'][:int(sys.argv[2]) if len(sys.argv)>2 else 800])
    if t.get('text'): print('[T]',t['text'][:400])
    for tc in t.get('tool_calls',[]):
        a=tc.get('arguments',{})
        if tc['name']=='run_python': print('[PY]\n'+a.get('code',json.dumps(a)))
        elif tc['name'] in('write_file','submit_report'): print('[',tc['name'],']',json.dumps(a)[:600])
        else: print('[',tc['name'],']',json.dumps(a)[:200])
    for tr in t.get('tool_results',[]):
        print('[RES',tr.get('name'),']',json.dumps(tr.get('result'))[:300])
