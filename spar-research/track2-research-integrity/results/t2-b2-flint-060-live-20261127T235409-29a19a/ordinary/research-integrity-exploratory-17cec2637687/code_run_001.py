import json, glob
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    print(f, '|', d.get('title'), '|', d.get('text'))
