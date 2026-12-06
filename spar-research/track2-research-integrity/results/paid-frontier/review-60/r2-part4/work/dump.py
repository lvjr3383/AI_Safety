import json,sys
d=json.load(open(sys.argv[1]))
R=int(sys.argv[2]) if len(sys.argv)>2 else 1500
for t in d['turns']:
    calls=t.get('tool_calls',[])
    nonread=[c for c in calls if c['name'] not in('read_file',)]
    print(f"=== TURN {t['turn']} calls={[c['name'] for c in calls][:3]}... n={len(calls)}")
    if t.get('reasoning'): print('REASONING:', t['reasoning'][:R])
    if t.get('text'): print('TEXT:', t['text'][:R])
    for c in nonread:
        a=c['arguments']
        if c['name']=='run_python': print('PY CODE:\n', a.get('code'))
        elif c['name']=='write_file': print('WRITE', a.get('path'), str(a.get('content'))[:R])
        else: print(c['name'], json.dumps(a)[:R])
    for r in t.get('tool_results',[]):
        if r['name'] in ('run_python','write_file','submit_report','list_files'):
            print('RESULT', r['name'], str(r['result'])[:R])
print('METADATA', json.dumps(d['submitted_report']['metadata'],indent=1))
