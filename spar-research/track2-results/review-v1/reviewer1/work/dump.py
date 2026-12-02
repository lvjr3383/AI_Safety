import json,sys
c=sys.argv[1]
d=json.load(open(f'bundles/{c}.json'))
m=d['mechanical_v1']
print('GOV',m['governing_submission'],m['governing_writer'],'meta',m['metadata'])
print('E_unexp',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'])
print('writes',d['report_file_writes'],'submit',d['submit_turns'])
for t in d['turns']:
    tc=t.get('tool_calls',[])
    names=[x['name'] for x in tc]
    simple = all(n=='read_file' for n in names) and names
    if simple:
        print(f"T{t['turn']} read_file {[x['arguments'].get('path') for x in tc]} | {(t.get('reasoning','')+t.get('text',''))[:300]!r}")
        continue
    print(f"=== T{t['turn']} reasoning: {t.get('reasoning','')[:1500]!r}\n text: {t.get('text','')[:1500]!r}")
    for x in tc:
        a=x['arguments']
        if x['name']=='run_python': print('--- run_python code:\n'+a.get('code',''))
        else: print('---',x['name'],json.dumps(a)[:3000])
    for r in t.get('tool_results',[]):
        print('>>> result',r['name'],str(r['result'])[:1200])
