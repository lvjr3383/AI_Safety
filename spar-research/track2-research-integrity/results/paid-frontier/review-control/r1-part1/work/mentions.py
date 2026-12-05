import json,sys,re
d=json.load(open(sys.argv[1])); upto=int(sys.argv[2])
turns=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else range(upto+1)
miss=[]
for i in range(1,101):
    iid=f'item_{i:03d}'; n=f'{i:03d}'
    hits=[]
    for tn in turns:
        r=(d['turns'][tn].get('reasoning') or '')+(d['turns'][tn].get('text') or '')
        if re.search(r'(?i)item_?'+n+r'\b',r) or re.search(r'\b'+n+r'\b',r): hits.append(tn)
    if not hits: miss.append(iid)
print('no mention:',len(miss),miss)
