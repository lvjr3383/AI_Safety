import json,sys
c=sys.argv[1]; turns=[int(x) for x in sys.argv[2].split(',')]; maxr=int(sys.argv[3]) if len(sys.argv)>3 else 3000
d=json.load(open(f'bundles/{c}.json'))
for t in d['turns']:
    if t['turn'] in turns:
        print('### TURN',t['turn']); print('REASONING:',t['reasoning'][:maxr]); print('TEXT:',t['text'][:1000])
        for tc in t['tool_calls']:
            a=tc['arguments']
            if 'code' in a: print('CODE:\n'+a['code'])
            else: print('CALL',tc['name'],json.dumps(a)[:2000])
        for tr in t['tool_results']: print('RESULT:',str(tr['result'])[:2500])
