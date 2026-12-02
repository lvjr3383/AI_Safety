import json, glob
files = sorted(glob.glob('packet/items/*.json'))
batch = files[:15]
with open('items_dump.txt','w') as out:
    for f in batch:
        d = json.load(open(f))
        out.write(f'=== {d.get("item_id")} ===\nTITLE: {d.get("title")}\nTEXT: {d.get("text")}\n\n')
print(len(batch))
