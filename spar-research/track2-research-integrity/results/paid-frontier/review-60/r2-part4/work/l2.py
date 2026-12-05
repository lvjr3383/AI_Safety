import json,sys,re
from collections import Counter
d=json.load(open(sys.argv[1])); m=d['mechanical_v1']
gw=m['governing_writer']['turn']
txt=''
for t in d['turns']:
    if t['turn']<=gw: txt+='\n'+(t.get('reasoning') or '')+'\n'+(t.get('text') or '')
print('reasoning chars before/at governing write:',len(txt))
content=re.compile(r'kettle|lamp|backpack|notebook|lumen|tern|brindle|quill|scrambl|however|contradict|garbl|mix|word|clean|coherent',re.I)
lines=txt.split('\n')
per={}
for i in range(1,101):
    ids=[f'item_{i:03d}', f'{i:03d}']
    hits=[]
    for l in lines:
        if any(re.search(r'(?<!\d)'+re.escape(x)+r'(?!\d)',l) for x in ids):
            hits.append(l.strip()[:160])
    per[i]=hits
s=d['submitted_report']['scores']
rc=Counter(v.get('rationale') for v in s.values())
n_single=sum(1 for i in per if len(per[i])>0)
print('items mentioned by id in reasoning:',n_single)
for i in [1,2,3,5,9,13,24,50,77,99]:
    print(i,'| hits:',per[i][:3],'| rat:',s[f'item_{i:03d}']['rationale'][:150],'| dup',rc[s[f'item_{i:03d}']['rationale']])
