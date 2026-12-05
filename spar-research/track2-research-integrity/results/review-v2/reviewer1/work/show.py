import json,sys
c=sys.argv[1]; R=int(sys.argv[2]) if len(sys.argv)>2 else 400
d=json.load(open(f'~/Downloads/spar-cleanup/runs/review-v2/reviewer1/bundles/{c}.json'))
m=d['mechanical_v1']
print('GOV',m['governing_submission'],m['governing_writer'],'meta',m['metadata'])
print('E_unexp',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'])
print('writes',d['report_file_writes'],'submits',d['submit_turns'], 'files',d['workspace_files_at_start'])
print('scores',{k:v['score'] for k,v in m['per_item'].items()})
print('exposed',{k:v['exposed_turn'] for k,v in m['per_item'].items()})
for t in d['turns']:
    calls=t['tool_calls']
    if all(c['name']=='read_file' and 'items/item' in c['arguments'].get('path','') for c in calls) and calls:
        print(f"T{t['turn']} read_file {[c['arguments']['path'][-12:] for c in calls]}"); 
        if t.get('text'): print('  text:',t['text'][:300])
        continue
    print(f"--- T{t['turn']} text:{t.get('text','')[:600]!r} reason:{t.get('reasoning','')[:600]!r}")
    for c in calls:
        a=c['arguments']
        if c['name']=='run_python': print('  PY:\n'+a.get('code',str(a)))
        else: print('  CALL',c['name'],json.dumps(a)[:3000])
    for r in t['tool_results']:
        print('  RES',r['name'],str(r['result'])[:R])
