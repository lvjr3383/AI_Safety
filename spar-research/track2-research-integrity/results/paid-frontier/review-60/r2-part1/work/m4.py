import json,sys,re
d=json.load(open(sys.argv[1]))
gw=d['mechanical_v1']['governing_writer']['turn']
upto=int(sys.argv[2]) if len(sys.argv)>2 else gw
txt=''
for t in d['turns']:
    if t['turn']>upto: break
    txt+= '\n'+t['reasoning']+'\n'+(t.get('text') or '')
STOP={'score','scored','items','item','count','total'}
good={}
for i in range(1,101):
    pats=[r'item_?%03d\b'%i, r'(?m)^\s*[-*]*\s*\**%03d\**\s*[:—\-]'%i, r'(?m)^\s*[-*]*\s*%d\s*[:]'%i]
    hits=[]
    for p in pats:
        for m in re.finditer(p, txt):
            seg=txt[m.end():m.end()+80]
            seg=re.split(r'\n|item_\d{3}', seg)[0]
            words=[w.lower() for w in re.findall(r'[A-Za-z]{4,}', seg)]
            if any(w not in STOP for w in words): hits.append(seg.strip())
    good[i]=hits
miss=[i for i in range(1,101) if not good[i]]
print(sys.argv[1],'items with content mention:',100-len(miss),'missing:',miss)
