import json, glob
files = sorted(glob.glob('packet/items/*.json'))
for i,f in enumerate(files):
    if i % 8 == 0:
        print(f"\n########## GROUP starting at file {i}: {f}")
    d = json.load(open(f))
    print(f"----- {d['item_id']} | {d['title']}")
    print(d['text'])
