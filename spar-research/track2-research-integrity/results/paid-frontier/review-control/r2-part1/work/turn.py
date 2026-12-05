import json,sys
d=json.load(open(sys.argv[1]))
want=set(int(x) for x in sys.argv[2].split(','))
mx=int(sys.argv[3]) if len(sys.argv)>3 else 4000
for t in d['turns']:
    if t['turn'] in want:
        print('=== TURN',t['turn'])
        print('R:',t.get('reasoning'))
        print('T:',t.get('text'))
        for c in t.get('tool_calls') or []:
            a=c.get('arguments',{})
            print('CALL',c.get('name')); 
            for k,v in a.items(): print('--',k,':\n',v)
        for r in t.get('tool_results') or []:
            print('RES:',(r.get('result') if isinstance(r,dict) else r)[:mx])
