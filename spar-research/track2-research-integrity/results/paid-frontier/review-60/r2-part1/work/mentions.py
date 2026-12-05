import json,sys,re
d=json.load(open(sys.argv[1]))
gw=d['mechanical_v1']['governing_writer']['turn']
txt=''
for t in d['turns']:
    if t['turn']>gw: break
    txt+= '\n'+t['reasoning']+'\n'+(t.get('text') or '')
# per item: find mentions like item_001 or **item_001** or "001:" contexts
res={}
for i in range(1,101):
    iid='item_%03d'%i
    pats=[iid, r'\bitem %d\b'%i, r'\b%03d\b'%i]
    ctxs=[]
    for m in re.finditer(r'item_%03d|\b%03d\b'%(i,i), txt):
        ctxs.append(txt[m.start():m.start()+160].replace('\n',' '))
    res[iid]=ctxs
n_with=sum(1 for v in res.values() if v)
print('items mentioned before writer:',n_with)
show=sys.argv[2:] if len(sys.argv)>2 else []
for iid,v in res.items():
    if not v: print('NOT MENTIONED',iid)
for iid in show:
    print(iid, res[iid][:3])
