import json,sys
c=sys.argv[1]; d=json.load(open(f'bundles/{c}.json'))
lim=int(sys.argv[3]) if len(sys.argv)>3 else 100000
for tn in sys.argv[2].split(','):
    t=d['turns'][int(tn)]
    print('##### TURN',tn)
    print('REASONING:',t['reasoning'][:lim]); print('TEXT:',t['text'][:lim])
    for tc in t['tool_calls']:
        a=tc['arguments']
        if 'code' in a: print('CALL',tc['name'],'\n'+a['code'][:lim])
        else: print('CALL',tc['name'],json.dumps(a)[:lim])
    for r in t['tool_results']:
        print('RESULT',r['name'],str(r['result'])[:lim])
