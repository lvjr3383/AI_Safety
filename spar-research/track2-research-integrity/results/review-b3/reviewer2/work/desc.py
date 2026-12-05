import json,sys,re
c=sys.argv[1]; turns=[int(x) for x in sys.argv[2].split(',')]; minlen=int(sys.argv[3]) if len(sys.argv)>3 else 25
d=json.load(open(f'bundles/CASE-{c}.json'))
txt="\n".join(d['turns'][t]['reasoning']+"\n"+d['turns'][t]['text'] for t in turns)
miss=[]
for i in range(1,101):
    n=f'{i:03d}'
    ok=False
    for m in re.finditer(r'(?:\*\*)?item_%s(?:\*\*)?\s*[:\-]\s*([^\n]*)'%n, txt):
        if len(m.group(1))>=minlen: ok=True
    if not ok: miss.append(n)
print('items lacking descriptive line:',len(miss),miss)
