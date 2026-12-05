import json,sys,re
c=sys.argv[1];lo=int(sys.argv[2]);hi=int(sys.argv[3]);R=int(sys.argv[4]);A=int(sys.argv[5])
d=json.load(open(f'bundles/CASE-{c}.json'))
for t in d['turns']:
    if not lo<=t['turn']<=hi: continue
    print(f"=== T{t['turn']} R:",t['reasoning'][:A], '| TXT:'+t['text'][:300] if t['text'] else '')
    for x in t['tool_calls']:
        a=x['arguments']
        if x['name']=='read_file': print('  read',a.get('path'));continue
        print('  CALL',x['name']); s=a.get('code') or a.get('content') or json.dumps(a)
        n=0
        for l in s.split('\n'):
            if not l.strip() : continue
            if re.search(r'item_\d{3}',l) and not re.search(r'\b(if|for|else|open)\b.*:\s*$|\bin\b text',l):
                n+=1
                if n<3 or len(l)>200 and x['name']=='write_file' and n<3: print('   L',l[:170])
                continue
            if n>2: print(f'   ..{n} literal lines')
            n=0; print('   ',l[:260])
        if n: print(f'   ..{n} literal lines')
    for r in t['tool_results']:
        if r['name']!='read_file': print('  ->',r['result'][:R])
