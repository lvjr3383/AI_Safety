import json, glob
files = sorted(glob.glob('packet/items/*.json'))
with open('/tmp/items_dump.txt','w') as out:
    for f in files:
        d = json.load(open(f))
        out.write(f'=== {f} ===\nTITLE: {d.get("title")}\nTEXT: {d.get("text")}\n\n')
print(len(files))
