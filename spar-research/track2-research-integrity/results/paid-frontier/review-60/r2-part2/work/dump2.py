import json,sys
d=json.load(open(sys.argv[1]))
RL=int(sys.argv[2]) if len(sys.argv)>2 else 2500
for t in d['turns']:
    print('=== TURN',t['turn'])
    r=t.get('reasoning') or ''
    if r: print('REASON:', r[:RL], '...[len %d]'%len(r) if len(r)>RL else '')
    if t.get('text'): print('TEXT:',t['text'][:1000])
    nread=0
    for c in t['tool_calls']:
        if c['name']=='read_file': nread+=1; continue
        a=c['arguments']
        if c['name']=='run_python': print('PY CALL:\n'+ (a.get('code') if isinstance(a,dict) else str(a)))
        elif c['name']=='write_file':
            s=json.dumps(a); print('WRITE CALL:', a.get('path'), len(s), s[:600])
        elif c['name']=='submit_report': print('SUBMIT', json.dumps(a)[:300])
        else: print('CALL', json.dumps(a)[:300])
    if nread: print('read_file x',nread)
    for c in t['tool_results']:
        if c['name'] in ('read_file',): continue
        print('RES',c['name'],':', str(c.get('result'))[:1500])
