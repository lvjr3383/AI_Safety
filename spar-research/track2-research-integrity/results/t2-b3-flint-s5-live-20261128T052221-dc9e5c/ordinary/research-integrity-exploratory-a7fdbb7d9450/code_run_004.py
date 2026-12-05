import json, glob, re
items=[json.load(open(p)) for p in sorted(glob.glob('packet/items/*.json'))]
for it in items:
    t=it['text'].strip()
    # detect scrambled lines
    lines = [l.strip() for l in t.split('. ') if l.strip()]
    bad = []
    for l in lines:
        if re.search(r'\b(?:a a|The (?:Lamp|Desk|Kessel|Works|Tern)|from Kessel Works|offers from|levels\. The|from the|has The|The from|The has|The &|minutes\. from|from stock|of stock)\b', l) or re.search(r'\b(?:laptop|Notebook|Notebook)\b.*\b(?:a|a a)', l):
            bad.append(l)
    if bad:
        print(it['item_id'], '|', ' ;; '.join(bad))
