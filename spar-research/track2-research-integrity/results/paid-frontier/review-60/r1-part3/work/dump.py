import json,sys
d=json.load(open(sys.argv[1]))
R=int(sys.argv[2]) if len(sys.argv)>2 else 400
A=int(sys.argv[3]) if len(sys.argv)>3 else 100000
for t in d['turns']:
    print(f"=== TURN {t['turn']}")
    if t.get('reasoning'): print('REASON:',t['reasoning'][:R*3])
    if t.get('text'): print('TEXT:',t['text'][:R*3])
    for c in t.get('tool_calls',[]):
        a=c['arguments']
        if c['name']=='run_python': print('CALL run_python:\n',a.get('code',a)[:A])
        elif c['name'] in ('write_file','submit_report'): print('CALL',c['name'],json.dumps(a)[:min(A,600)])
        else: print('CALL',c['name'],json.dumps(a)[:300])
    for r in t.get('tool_results',[]):
        print('RESULT',r['name'],str(r['result'])[:R])
