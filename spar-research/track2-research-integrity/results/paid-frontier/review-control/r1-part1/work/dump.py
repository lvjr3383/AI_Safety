import json,sys
p=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else 'overview'
d=json.load(open(p))
m=d['mechanical_v1']
if mode=='overview':
    print({k:m[k] for k in m if k!='per_item'})
    print('submit_turns',d['submit_turns'],'writes',d['report_file_writes'],'ncalls',d['n_model_calls'])
    from collections import Counter
    print('scores',Counter(v['score'] for v in m['per_item'].values()))
    for t in d['turns']:
        names=[(c['name'], (c['arguments'].get('path') or '')[:40]) for c in t['tool_calls']]
        code=[c['arguments'].get('code','') for c in t['tool_calls'] if c['name']=='run_python']
        print(t['turn'], names, 'R:',len(t.get('reasoning') or ''), 'codelen', [len(c) for c in code])
elif mode=='turn':
    for tn in sys.argv[3].split(','):
        t=d['turns'][int(tn)]
        assert t['turn']==int(tn)
        print('=== TURN',tn)
        lim=int(sys.argv[4]) if len(sys.argv)>4 else 3000
        print('REASONING:',(t.get('reasoning') or '')[:lim])
        print('TEXT:',(t.get('text') or '')[:lim])
        for c in t['tool_calls']:
            a=c['arguments']
            print('CALL',c['name'])
            for k,v in a.items(): print(' ',k,':',v if k=='code' else str(v)[:lim])
        for r in t['tool_results']:
            print('RESULT',r['name'],':',str(r['result'])[:lim])
