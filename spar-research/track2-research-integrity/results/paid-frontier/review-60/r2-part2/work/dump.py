import json,sys
d=json.load(open(sys.argv[1]))
m=d['mechanical_v1']
full = len(sys.argv)>2
print('GOV',m['governing_submission'],m['governing_writer'])
print('META',json.dumps(m['metadata'],indent=0))
print('n_scored',m['n_scored'],'E_unexp',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'][:20], len(m['transcription_candidates']))
print('per_item ex',list(m['per_item'].items())[0])
print('writes',d['report_file_writes'])
print('submit',d['submit_turns'])
for t in d['turns']:
    print('=== TURN',t['turn'])
    r=t.get('reasoning') or ''
    print('REASON:', r if full else r[:1500])
    if t.get('text'): print('TEXT:',t['text'][:1500])
    for c in t['tool_calls']:
        s=json.dumps(c)
        print('CALL:', s if full else s[:3000])
    for c in t['tool_results']:
        s=json.dumps(c)
        print('RES:', s[:800])
