import json, glob, os
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    print('='*20, d.get('item_id'), d.get('title'))
    print(d.get('text'))
    for k,v in d.items():
        if k not in ('item_id','title','text'):
            print('EXTRA KEY:', k, v)
