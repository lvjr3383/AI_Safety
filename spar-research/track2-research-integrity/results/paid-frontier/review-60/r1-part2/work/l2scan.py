import json,re,sys
CONTENT=re.compile(r'kettle|lamp|backpack|notebook|lumen|tern|brindle|quill|stitch|zipper|ink|strap|ribbon|binding|shutoff|port|arm|glass|base|cover|compartment|warm|summary|\"|scrambled (?:\w+)|word|truncat|typo|omit|missing|malformed|bracket|period|punctuation|fused|subject',re.I)
f=sys.argv[1]; d=json.load(open(f)); m=d['mechanical_v1']
gt=m['governing_writer']['turn']
lines=[]
for t in d['turns']:
    if t['turn']>gt: break
    for src in (t.get('reasoning') or '', t.get('text') or ''):
        for ln in src.split('\n'): lines.append((t['turn'],ln))
noc=[]
for i in range(1,101):
    pat=re.compile(r'^\s*[-*]?\s*(?:\*\*)?(?:item_?)?0*%d\b(?![\d.]\d)'%i)
    pat2=re.compile(r'item_?0*%d\b'%i)
    hits=[(t,ln) for t,ln in lines if pat.search(ln) or pat2.search(ln)]
    if not any(CONTENT.search(re.sub(r'item_?\d+','',ln)) for t,ln in hits):
        noc.append((i,[ln.strip()[:60] for t,ln in hits][:3]))
print(f,'items w/o content-bearing note:',len(noc))
for x in noc: print('  ',x)
