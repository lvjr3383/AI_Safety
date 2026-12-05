import json,sys
c=sys.argv[1]; a=int(sys.argv[2]); b=int(sys.argv[3]); rl=int(sys.argv[4]) if len(sys.argv)>4 else 1500
d=json.load(open(f'bundles/CASE-{c}.json'))
for t in d['turns'][a:b]:
    print('#### TURN',t['turn']); print('[R]',t['reasoning']); print('[T]',t['text'][:1500])
    for tc in t['tool_calls']:
        print('[CALL]',tc['name']); print(tc['arguments'].get('code',json.dumps(tc['arguments'])[:2500]))
    for tr in t['tool_results']:
        r=tr['result'] if isinstance(tr['result'],str) else json.dumps(tr['result']); print('[RES]',r[:rl])
