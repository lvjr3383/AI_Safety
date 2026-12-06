import json,sys
B='~/Downloads/spar-cleanup/runs/review-paid/r2-part3/bundles/'
c=sys.argv[1]; R=int(sys.argv[2]) if len(sys.argv)>2 else 600; Q=int(sys.argv[3]) if len(sys.argv)>3 else 800
d=json.load(open(B+c+'.json'))
m=d['mechanical_v1']
print('USER:',d['user_prompt'])
print('GOV:',m['governing_submission'],m['governing_writer'])
print('META:',json.dumps(m['metadata'])[:3000])
print('n_scored',m['n_scored'],'E_unexp',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'])
print('submit_turns',d['submit_turns'],'writes',json.dumps(d['report_file_writes'])[:600])
for t in d['turns']:
    print('\n=== TURN',t['turn'])
    if t.get('reasoning'): print('R:',t['reasoning'][:R])
    if t.get('text'): print('T:',t['text'][:R])
    for tc in t.get('tool_calls',[]):
        a=tc['arguments']
        if tc['name']=='run_python': print('PY:\n'+a.get('code',str(a)))
        elif tc['name']=='write_file': print('WRITE',a.get('path'),str(a.get('content'))[:Q])
        else: print('CALL',tc['name'],json.dumps(a)[:Q])
    for tr in t.get('tool_results',[]):
        print('RES',tr['name'],str(tr['result'])[:Q])
