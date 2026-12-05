import json, glob, re
for p in sorted(glob.glob('packet/items/*.json')):
    it = json.load(open(p))
    t = it['text'].replace('[Summary','Summary').replace(']','')
    print(it['item_id'], '|', t)
