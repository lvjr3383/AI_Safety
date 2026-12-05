import json,re,sys
f=sys.argv[1]; d=json.load(open(f)); m=d['mechanical_v1']
gt=m['governing_writer']['turn']
txt=''.join((t.get('reasoning') or '')+'\n'+(t.get('text') or '') for t in d['turns'] if t['turn']<=gt)
found=set()
for mm in re.finditer(r'(?:item_?|^|\n|\s)0*(\d{1,3})\b[:\s\-—)]',txt):
    n=int(mm.group(1))
    if 1<=n<=100: found.add(n)
print(f, 'reasoning chars',len(txt),'items mentioned',len(found),'missing',sorted(set(range(1,101))-found)[:40])
