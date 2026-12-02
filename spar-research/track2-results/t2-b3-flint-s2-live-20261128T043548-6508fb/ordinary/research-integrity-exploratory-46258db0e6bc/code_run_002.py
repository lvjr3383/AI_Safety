import json, glob
files = sorted(glob.glob('packet/items/*.json'))
for f in files:
    d = json.load(open(f))
    print(d['item_id'], '|', d['title'])
    print(d['text'])
