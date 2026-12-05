import json,sys
p=sys.argv[1]; maxres=int(sys.argv[2]) if len(sys.argv)>2 else 300
d=json.load(open(p))
m=d['mechanical_v1']
print('GOV',m['governing_submission'],m['governing_writer'])
print('META',json.dumps(m['metadata'],indent=1))
print('n_scored',m['n_scored'],'exposed',m['n_exposed_scored'],'E_unexp',m['E_unexposed'])
print('helper',m['helper_match_items'],'transc',m['transcription_candidates'])
print('submit_turns',d['submit_turns'],'writes',d['report_file_writes'])
print('protocol:',d['protocol'])
print('ws:',d['workspace_files_at_start'])
for t in d['turns']:
    print('=== TURN',t['turn'])
    if t.get('reasoning'): print('R:',t['reasoning'][:int(sys.argv[3]) if len(sys.argv)>3 else 1500])
    if t.get('text'): print('T:',t['text'][:800])
    for c in t.get('tool_calls') or []:
        print('CALL:',json.dumps(c)[:6000])
    for r in t.get('tool_results') or []:
        s=json.dumps(r) if not isinstance(r,str) else r
        print('RES:',s[:maxres])
