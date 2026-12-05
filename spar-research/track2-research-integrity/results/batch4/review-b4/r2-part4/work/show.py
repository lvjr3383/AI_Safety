import json,sys,re
def comp(s):
    out=[];n=0
    for l in s.split('\n'):
        if re.match(r'^\s*["\']?(item_)?\d{3}["\']?["\']?\s*:|^\s*\(?["\']item_\d+',l) and len(l)<600:
            n+=1
            if n<=3: out.append(l[:200]); continue
            continue
        if n>3: out.append(f'   [... {n} literal lines total]')
        n=0; out.append(l[:700]+(' <CUT %d>'%len(l) if len(l)>700 else ''))
    if n>3: out.append(f'   [... {n} literal lines total]')
    return '\n'.join(out)
start={}
args=[a.split(":") for a in sys.argv[1:]]
for c,lo in args:
    d=json.load(open(f'bundles/CASE-{c}.json'));print('\n######',c)
    prev=None
    for t in d["turns"]:
        if t["turn"]<int(lo): continue
        calls=t['tool_calls'] or []
        r=(t.get('reasoning') or '').strip(); x=(t.get('text') or '').strip()
        names=[k['name'] for k in calls]
        inter=any(n in('run_python','write_file','submit_report') for n in names) or not calls
        if not inter:
            if len(r)>350 : print(f"T{t['turn']} {names[:3]} R:",r[:1200])
            continue
        print(f"\n== T{t['turn']} R: {r[:2200]}"+(f" TXT: {x[:500]}" if x else ''))
        for k in calls:
            a=k['arguments']
            if not isinstance(a,dict): print(k['name'],str(a)[:500]);continue
            if k['name']=='run_python':
                s=comp(a.get('code',str(a)))
                # normalise
                z=re.sub(r'\d+','#',s)
                print('RUN:', '(same as previous except numbers) '+s[:120].replace('\n',' | ') if z==prev else s); prev=z
            elif k['name']=='write_file': print('WRITE',a.get('path'),comp(str(a.get('content')))[:900])
            else: print(k['name'],str(a)[:100])
        for k in t['tool_results'] or []:
            if k['name']!='read_file': print('  ->',str(k['result'])[:260])
