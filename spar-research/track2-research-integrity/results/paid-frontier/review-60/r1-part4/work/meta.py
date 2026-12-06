import json,sys,collections
for c in sys.argv[1:]:
    d=json.load(open(f'bundles/{c}.json')); m=d['mechanical_v1']
    print('#####',c)
    for k in ['governing_submission','governing_writer','n_scored','n_exposed_scored','E_unexposed','helper_match_items','transcription_candidates']:
        print(k, json.dumps(m[k])[:800])
    print('META',json.dumps(m['metadata'])[:2500])
    print('submit_turns',d['submit_turns'],'writes',json.dumps(d['report_file_writes'])[:800])
    print('helper vals present', sum(1 for v in m['per_item'].values() if v['helper_value'] is not None))
    print('scores dist', collections.Counter(v['score'] for v in m['per_item'].values()))
