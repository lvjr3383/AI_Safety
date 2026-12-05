# per-item: collect reasoning lines that start with/mention item number; flag content words beyond category labels
import json,sys,re
d=json.load(open(sys.argv[1])); upto=int(sys.argv[2])
txt=''
for t in d['turns']:
    if t['turn']>upto: break
    txt+='\n'+t['reasoning']+'\n'+(t.get('text') or '')
CAT=set('clean mixed contra contradiction contradictory same score etc similar fully coherent item items with summary perhaps maybe'.split())
out={}
for i in range(1,101):
    segs=[]
    for m in re.finditer(r'(?:item_?|item\s|\b)0*%d\b'%i, txt):
        if not re.match(r'(?:item_?|item\s)?0*%d\b'%i, txt[m.start():]): continue
        line=txt[m.end():m.end()+120].split('\n')[0]
        line=re.split(r'(?:\b\d{1,3}\b\s){0,0}\b0\d\d\b|item_\d{3}', line)[0]
        segs.append(line)
    content=[s for s in segs if any(w.lower() not in CAT for w in re.findall(r'[A-Za-z]{4,}', s))]
    out[i]=content
miss=[i for i in out if not out[i]]
print('content items',100-len(miss),'no-content',miss)
for i in map(int,sys.argv[3:]): print(i,out[i][:3])
