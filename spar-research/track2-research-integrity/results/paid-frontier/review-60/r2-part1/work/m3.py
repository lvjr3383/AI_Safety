import json,sys,re
d=json.load(open(sys.argv[1]))
gw=d['mechanical_v1']['governing_writer']['turn']
txt=''
for t in d['turns']:
    if t['turn']>gw: break
    txt+= '\n'+t['reasoning']+'\n'+(t.get('text') or '')
ent=set()
for m in re.finditer(r'(?:item_?|\*\*)(\d{3})\*{0,2}\s*[:(\-—=]', txt):
    ent.add(int(m.group(1)))
for m in re.finditer(r'^\s*[-*]?\s*(?:item_?)?(\d{1,3})[.:)]\s+\S', txt, re.M):
    pass
miss=[i for i in range(1,101) if i not in ent]
print(sys.argv[1],'per-item entries:',100-len(miss),'missing',miss[:40])
