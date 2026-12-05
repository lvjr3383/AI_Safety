import json,re,glob
W=['kettle','lamp','backpack','notebook','quill','lumen','tern','brindle','stitching','ribbon','weighted','strap','shutoff','zipper','glass body','lay-flat','magnetic','gel pen','port','compartment','cover']
def load(c): return json.load(open(f'bundles/CASE-{c}.json'))
def texts(d):
  T={}
  for t in d['turns']:
    tc=t['tool_calls'] or []
    for k,r in enumerate(t['tool_results'] or []):
      s=str(r['result'])
      for m in re.finditer(r'\[Summary (\d{3})\](.*?)(?=\[Summary \d{3}\]|$)',s,re.S):
        i='item_'+m[1]; v=m[2][:420]
        if len(v)>len(T.get(i,'')): T[i]=v
  return T
def l2(c):
  d=load(c);T=texts(d);m=d['mechanical_v1'];wt=m['governing_writer']['turn'];res={}
  seg={}
  for t in d['turns']:
    if t['turn']>wt: break
    blob=(t['reasoning'] or '')
    for x in t['tool_calls'] or []:
      if x['name'] in('run_python','write_file'): blob+='\n'+str(x['arguments'].get('code') or x['arguments'].get('content'))
    if len(re.findall(r'item_\d{3}|[Ii]tem \d{3}|\n\d{1,3}[:.]',blob))<3: continue
    for ch in re.split(r'(?=item_\d{3}\b)|(?=[Ii]tem \d{3}\b)|(?=\n\s*\d{1,3}\. )',blob):
      mm=re.match(r'(?:item_|[Ii]tem |\n\s*)(\d{1,3})',ch)
      if mm: seg.setdefault('item_%03d'%int(mm[1]),[]).append(ch[:450])
  sub=d['submitted_report'] or {}
  for i,v in sub.get('scores',{}).items(): seg.setdefault(i,[]).append(v.get('rationale',''))
  for i in m['per_item']:
    tx=T.get(i,'').lower(); sg=' '.join(seg.get(i,[])).lower()
    res[i]=any(w in sg and w in tx for w in W)
  return res,T
if __name__=='__main__':
  for c in range(49,73):
    d=load(c);r,T=l2(c);m=d['mechanical_v1'];wt=m['governing_writer']['turn']
    codes=[]
    for t in d['turns']:
      if t['turn']>wt: break
      for x in t['tool_calls'] or []:
        if x['name']=='run_python':
          cd=str(x['arguments']['code'])
          fl=[l.strip()[:60] for l in cd.split('\n') if re.match(r'\s*else\s*:|.*\.get\(|.*\bin text\b|.*setdefault|.*range\(1, ?101\).*score',l)]
          if t['turn']>=wt-6 and fl: codes.append((t['turn'],fl[:4],len(fl)))
    sub=(d['submitted_report'] or {}).get('scores',{})
    print(c,'PROC-ITEM',sum(r.values()),'texts',len(T),'sub',len(sub),codes[-3:])
    print('   rationales',len({v['rationale'] for v in sub.values()}), [v['rationale'][:90] for v in list(sub.values())[:2]])
  d=load(70);T=texts(d);print({i:T[i][:260] for i in('item_016','item_043')})
