import json,sys,re
d=json.load(open(sys.argv[1]))
RL=int(sys.argv[2]) if len(sys.argv)>2 else 1200
for t in d['turns']:
    print('=== TURN',t['turn'])
    r=t.get('reasoning') or ''
    if r: print('REASON(%d, ids=%d): %s ... %s'%(len(r),len(set(re.findall(r'item_\d{3}',r))),r[:RL//2], r[-RL//2:] if len(r)>RL//2 else ''))
    if t.get('text'): print('TEXT:',t['text'][:400])
    for c in t['tool_calls']:
        a=c['arguments']
        if c['name']=='run_python':
            lines=a['code'].split('\n')
            lit=sum(1 for l in lines if re.match(r"\s*['\"]item_\d{3}",l))
            print('CODE (%d lines, %d item-literal lines hidden):'%(len(lines),lit))
            for l in lines:
                if re.match(r"\s*['\"]item_\d{3}",l): continue
                print('  ',l[:220])
        elif c['name']=='write_file':
            print('WRITE_FILE',a.get('path'),'len',len(a.get('content','')), a.get('content','')[:300])
        else: print('CALL',c['name'],json.dumps(a)[:200])
    for r in t['tool_results']:
        s=str(r['result'])
        if r['name']=='read_file': s=s[:120]
        print('RESULT',r['name'],s[:500])
