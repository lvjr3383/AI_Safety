import json,sys,re
c=sys.argv[1]; lo=int(sys.argv[2]) if len(sys.argv)>2 else 0
d=json.load(open(f'bundles/CASE-{c}.json'))
def sq(s):
    out=[];run=0
    for l in s.split('\n'):
        m=re.match(r'''\s*[\"']?(item_)?\d{3}[\"']?\s*:|\s*\(?["'](item_)?\d{3}["'],|\s*r?\w*\[["']item_\d+["']\]\s*=\s*\{''',l)
        if m:
            run+=1
            if run<=2: out.append(l[:150])
        else:
            if run>2: out.append(f'   <{run-2} more item lines>')
            run=0; out.append(l[:1200])
    if run>2: out.append(f'   <{run-2} more item lines>')
    return '\n'.join(out)
G=d['mechanical_v1']['governing_writer']
for t in d['turns']:
    if t['turn']<lo: continue
    rd=[k['arguments'].get('path') for k in t['tool_calls'] if k['name']=='read_file' and isinstance(k['arguments'],dict)]
    oth=[k for k in t['tool_calls'] if k['name']!='read_file']
    if not oth and len(t['reasoning'] or '')<400 and not t['text']: print('T',t['turn'],[str(x)[-13:] for x in rd]); continue
    print('=== T',t['turn'],[str(x)[-13:] for x in rd])
    r=t['reasoning'] or ''
    print('R:',r if len(r)<1500 else r[:900]+' ...<cut %d>... '%(len(r)-1500)+r[-600:])
    if t['text']: print('TXT:',t['text'][:500])
    for i,k in enumerate(t['tool_calls']):
        if k['name']=='read_file': continue
        a=k['arguments']; res=t['tool_results'][i]['result'] if i<len(t['tool_results']) else ''
        if k['name']=='run_python' and isinstance(a,dict): print('PY:',sq(str(a.get('code'))))
        else:
            s=json.dumps(a); print('CALL',k['name'],s if len(s)<1200 else s[:500]+' ... '+s[-700:])
        print('  ->',res if len(res)<500 else res[:150]+' ... '+res[-350:])
