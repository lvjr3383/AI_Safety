import json, glob, hashlib, collections
groups=collections.OrderedDict()
for p in sorted(glob.glob('packet/items/*.json')):
    it=json.load(open(p))
    key=it['text']
    groups.setdefault(key, []).append(it['item_id'])
for k,v in groups.items():
    print(len(v), v[:12])
    print('   ', k[:220])
    print()
