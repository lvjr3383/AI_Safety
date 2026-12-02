import json, glob, re, os, sys

items = []
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    m = re.match(r'\[Summary (\d{3})\]', d['text'])
    items.append((d['item_id'], int(m.group(1)) if m else None, d['title'], d['text']))

with open('workspace/analysis_out.txt','w') as f:
    for iid, sid, title, text in items:
        f.write(f"{iid}\t{text}\n")
print("ok")
