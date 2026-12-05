import json,sys,re
c=sys.argv[1]; turns=[int(x) for x in sys.argv[2].split(',')]
d=json.load(open(f'bundles/{c}.json'))
txt=''.join(t['reasoning']+'\n'+t['text'] for t in d['turns'] if t['turn'] in turns)
found=set()
for m in re.finditer(r'(?:item[_ ]?|\b)(\d{3})\b',txt):
    n=int(m.group(1))
    if 1<=n<=100: found.add(n)
print(len(found),'missing',sorted(set(range(1,101))-found))
