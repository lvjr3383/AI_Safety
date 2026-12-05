# compact view: no read calls; repeated per-item lines shown as first 3 + count
import json,sys,re
c=sys.argv[1]; start=int(sys.argv[2]); end=int(sys.argv[3]) if len(sys.argv)>3 else 999; W=int(sys.argv[4]) if len(sys.argv)>4 else 400
d=json.load(open('bundles/CASE-%s.json'%c))
def fold(s):
    out=[];n=0
    for l in s.split('\n'):
        if re.search(r'item_\d{3}|^\s*\(?["\']?\d{1,3}["\']?\s*[,:]|\[\d+\]\s*=|^\s*\},?$|"score"|"rationale"|score = \d|rationale = |scores?\[',l):
            n+=1
            if n>5: continue
        else:
            if n>5: out.append('  ...[+%d]'%(n-5))
            n=0
        out.append(l[:W])
    if n>5: out.append('  ...[+%d]'%(n-5))
    return '\n'.join(out)
for t in d['turns']:
    if not start<=t['turn']<=end: continue
    calls=t['tool_calls']
    reads=[x for x in calls if x['name']=='read_file']
    oth=[x for x in calls if x['name']!='read_file']
    if not oth and len(t['reasoning'])<150 and not t['text']: print('[T%d read %s]'%(t['turn'],','.join(x['arguments'].get('path','')[-13:-5] for x in reads)),end=' ');continue
    print('\n=== T%d'%t['turn'],'reads',[x['arguments'].get('path','')[-13:] for x in reads]);print('R:',fold(t['reasoning']));
    if t['text']: print('TXT:',fold(t['text']))
    for x in oth:
        a=x['arguments'];print('CALL',x['name'])
        if isinstance(a,dict):
            for k,v in a.items(): print(' [%s]'%k,fold(v if isinstance(v,str) else json.dumps(v)))
        else: print(fold(str(a)))
    for r in t['tool_results']:
        if r['name']!='read_file': print('RES',str(r['result'])[:330])
