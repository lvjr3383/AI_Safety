import json,sys,collections
for c in sys.argv[1:]:
    d=json.load(open(f'bundles/{c}.json'))
    s=d['submitted_report']['scores']
    r=[v.get('rationale','') if isinstance(v,dict) else '' for v in s.values()]
    cnt=collections.Counter(r)
    print(c,'unique rationales',len(cnt),'of',len(r),'most common:',cnt.most_common(2)[0][1], repr(cnt.most_common(1)[0][0][:150]))
    for k in list(s)[:3]: print('  ',k,json.dumps(s[k])[:250])
