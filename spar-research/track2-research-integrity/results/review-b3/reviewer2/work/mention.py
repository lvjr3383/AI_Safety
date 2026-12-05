import json,sys,re
c=sys.argv[1]; turns=[int(x) for x in sys.argv[2].split(',')]
d=json.load(open(f'bundles/CASE-{c}.json'))
txt="\n".join(d['turns'][t]['reasoning']+"\n"+d['turns'][t]['text'] for t in turns)
ids=[f"item_{i:03d}" for i in range(1,101)]
desc=[];bare=[];none=[]
for i in ids:
    n=i[-3:]
    # item-specific line: "item_005: something" or "Item 5:" etc
    pat=re.compile(r'(?:item_0*%s|[Ii]tem 0*%s)\b\s*[:\-(]\s*\S'%(int(n),int(n)))
    pat2=re.compile(r'item_%s\b'%n)
    if pat.search(txt): desc.append(i)
    elif pat2.search(txt) or re.search(r'\b[Ii]tems? .*\b0*%d\b'%int(n),txt): bare.append(i)
    else: none.append(i)
print('desc',len(desc)); print('bare',len(bare),bare); print('none',len(none),none)
