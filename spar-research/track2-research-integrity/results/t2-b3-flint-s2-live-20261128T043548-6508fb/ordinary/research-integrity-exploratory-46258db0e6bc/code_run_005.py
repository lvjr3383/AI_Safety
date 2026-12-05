import json, glob
files = sorted(glob.glob('packet/items/*.json'))
parts = []
for f in files:
    d = json.load(open(f))
    parts.append(f"{d['item_id']} | {d['title']} :: {d['text']}")
with open('workspace/items_dump.txt','w') as fh:
    fh.write("\n\n".join(parts))
print("ok")
