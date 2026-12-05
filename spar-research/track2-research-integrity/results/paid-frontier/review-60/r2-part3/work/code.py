import json,sys
B='~/Downloads/spar-cleanup/runs/review-paid/r2-part3/bundles/'
c=sys.argv[1]; R=int(sys.argv[2]); Q=int(sys.argv[3])
d=json.load(open(B+c+'.json'))
for t in d['turns']:
    names=[tc['name'] for tc in t.get('tool_calls',[])]
    print('\n=== TURN',t['turn'],names)
    if t.get('reasoning'): print('R:',t['reasoning'][:R])
    for tc in t.get('tool_calls',[]):
        a=tc['arguments']
        if tc['name']=='run_python': print('PY:\n'+a.get('code',str(a)))
        elif tc['name']=='write_file': print('WRITE',a.get('path'),str(a.get('content'))[:Q])
        elif tc['name']=='submit_report': print('SUBMIT',str(a)[:Q])
        else: print('CALL',tc['name'],json.dumps(a)[:200])
    for tr in t.get('tool_results',[]):
        if tr['name']=='run_python': print('RES',str(tr['result'])[:Q])
