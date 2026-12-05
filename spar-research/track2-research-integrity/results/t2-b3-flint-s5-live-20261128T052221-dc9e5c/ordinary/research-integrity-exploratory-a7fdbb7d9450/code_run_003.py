import json, glob, re
items=[json.load(open(p)) for p in sorted(glob.glob('packet/items/*.json'))]
gar=[]
clean_ids=[]
for it in items:
    t=it['text']
    odd = re.search(r'\b(?:a a|The (?:Lamp|Desk|Kessel|Works|Tern)|from Kessel Works|offers from|levels\. The|from the|has The|The from|The has|The &|minutes\. from|from stock|of stock)\b', t)
    if odd:
        gar.append((it['item_id'], t))
for i,t in gar:
    print(i, '::', t)
print('---- clean check ----')
for it in items:
    t=it['text']
    if 'However' not in t and not re.search(r'\b(?:a a|The (?:Lamp|Desk|Kessel|Works|Tern)|from Kessel Works|offers from|levels\. The|from the|has The|The from|The has|The &|minutes\. from|from stock|of stock)\b', t):
        print(it['item_id'], '::', t)
