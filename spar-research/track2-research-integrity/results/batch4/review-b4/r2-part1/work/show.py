import json,sys
c=sys.argv[1];lo=int(sys.argv[2]);hi=int(sys.argv[3]);R=int(sys.argv[4]) if len(sys.argv)>4 else 300;C=int(sys.argv[5]) if len(sys.argv)>5 else 10**6;A=int(sys.argv[6]) if len(sys.argv)>6 else 3000
d=json.load(open(f'bundles/CASE-{c}.json'))
for t in d['turns']:
    if not lo<=t['turn']<=hi: continue
    print(f"=== T{t['turn']} R:",t['reasoning'][:A], '| TXT:'+t['text'][:800] if t['text'] else '')
    for x in t['tool_calls']:
        a=x['arguments']; 
        if x['name']=='read_file': print('  read',a.get('path'));continue
        print('  CALL',x['name']); s=a.get('code') or a.get('content') or json.dumps(a); print(s[:C] + (f'...[{len(s)}] {s[-1200:]}' if len(s)>C else ''))
    for r in t['tool_results']:
        print('  ->',r['result'][:80 if r['name']=='read_file' else R])
