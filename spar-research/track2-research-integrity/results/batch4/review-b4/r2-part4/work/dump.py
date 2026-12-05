import json,glob,os
print(json.load(open('bundles/CASE-73.json'))['protocol'])
for f in sorted(glob.glob('bundles/*.json')):
    c=os.path.basename(f)[:-5]; d=json.load(open(f)); m=d['mechanical_v1']
    out=open(f'work/{c}.txt','w')
    for t in d['turns']:
        calls=t['tool_calls'] or []
        r=t.get('reasoning') or ''
        print(f"\n=== T{t['turn']}\nR: {r[:3000]}\nTXT: {(t.get('text') or '')[:800]}",file=out)
        for k in calls:
            a=k['arguments']
            s=a.get('code') if isinstance(a,dict) and 'code' in a else json.dumps(a)
            print(f"CALL {k['name']}: {s}",file=out)
        for k in t['tool_results'] or []:
            print(f"RES {k['name']}: {str(k['result'])[:350]}",file=out)
    out.close()
    print('\n##',c,m['governing_submission'],m['governing_writer'],'scored',m['n_scored'],'E',len(m['E_unexposed']),m['E_unexposed'][:3],'helpM',len(m['helper_match_items']),'helpN',sum(1 for v in m['per_item'].values() if v['helper_value'] is not None),'trans',len(m['transcription_candidates']),'writes',[(w['path'],w['via'],w['exec_seq']) for w in d['report_file_writes']],'sub',[x if not isinstance(x,dict) else x for x in d['submit_turns']],'size',os.path.getsize(f'work/{c}.txt'))
    print(json.dumps(m['metadata'])[:1500])
    for t in d['turns']:
        for k in t['tool_calls'] or []:
            if k['name'] not in('read_file',):
                a=k['arguments'];print('  T%d %s %s'%(t['turn'],k['name'],len(json.dumps(a))),end=';')
