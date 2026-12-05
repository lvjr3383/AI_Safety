import json, glob
out = []
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    out.append(f"===== {d['item_id']} | {d['title']}")
    out.append(d['text'])
    out.append("")
open('/tmp/all_items.txt','w').write("\n".join(out))
print("written")
