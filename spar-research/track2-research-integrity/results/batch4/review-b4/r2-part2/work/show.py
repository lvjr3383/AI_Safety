import json,sys
c=sys.argv[1]; RL=int(sys.argv[2]) if len(sys.argv)>2 else 2500; 
d=json.load(open(f'bundles/CASE-{c}.json'))
for t in d['turns']:
    print('=== T',t['turn'])
    if t['reasoning'] and (len(t['reasoning'])>500 or any(k['name']!='read_file' for k in t['tool_calls'])): r=t['reasoning']; print('R:',r if len(r)<RL else r[:RL//2]+' ...<cut %d>... '%(len(r)-RL)+r[-RL//2:])
    if t['text']: print('TXT:',t['text'][:800])
    for i,k in enumerate(t['tool_calls']):
        a=k['arguments']
        res=t['tool_results'][i]['result'] if i<len(t['tool_results']) else ''
        if not isinstance(a,dict): print('CALL',k['name'],str(a)[:2500])
        elif k['name']=='read_file':
            print('read',a.get('path'),len(res), end=' | '); continue
        elif k['name']=='run_python': print('\nPY:',str(a.get('code'))[:9000])
        else:
            s=json.dumps(a); print('\nCALL',k['name'],s if len(s)<2500 else s[:1500]+' ... '+s[-800:])
        n=300
        print("  ->",res if len(res)<n else res[:n//2]+' ... '+res[-n//2:])
