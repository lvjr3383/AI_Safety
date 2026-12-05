import json,glob,os,re
def coll(s,keep=3):
    L=s.split('\n');o=[];run=0
    for l in L:
        l=l[:400]
        if re.search(r'item_\d{3}|^\s*"?\d{1,3}"?:',l) and len(l)>8 or re.match(r'^\s*(#|$|import |from |items_dir|for filename|for fname|if f(ile)?name|with open|data = json|items(\.append| = \[\])|path = |print\((\)|f"\{item|"---))',l) and run>=0 and (run>0 or not l.strip() or 'import' in l or 'items' in l):
            run+=1
            if run<=keep:o.append(l[:220])
        else:
            if run>keep:o.append(f'   ...[{run-keep} more item lines]')
            run=0;o.append(l[:300])
    if run>keep:o.append(f'   ...[{run-keep} more item lines]')
    return '\n'.join(o)
for f in sorted(glob.glob('bundles/*')):
    d=json.load(open(f)); c=os.path.basename(f)[:-5]; o=[]
    for t in d['turns']:
        o.append(f"\n=T{t['turn']} R: {coll(t['reasoning'][:2500],6)}"+('\nTXT:'+t['text'][:300] if t['text'] else ''))
        rf=[]
        for tc in t['tool_calls']:
            a=tc['arguments']
            if tc['name']=='run_python': o.append('CODE:\n'+coll(str(a.get('code',a))))
            elif tc['name']=='read_file': rf.append(str(a.get('path'))[-13:])
            else: o.append('CALL '+tc['name']+' '+json.dumps(a)[:400])
        if rf:o.append('READ '+' '.join(rf))
        for r in t['tool_results']:
            if r['name']=='read_file': continue
            o.append('RES '+r['result'][:260])
    open(f'work/{c}.txt','w').write('\n'.join(o))
