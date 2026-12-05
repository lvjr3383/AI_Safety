import json,sys
c=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else 'all'
d=json.load(open(f'bundles/{c}.json'))
m=d['mechanical_v1']
if mode in('all','meta'):
    print('PROTOCOL',d['protocol']); print('SYS',d['system_prompt']); print('USER',d['user_prompt'])
    for k in ['governing_submission','governing_writer','metadata','n_scored','n_exposed_scored','E_unexposed','helper_match_items','transcription_candidates']:
        print(k, json.dumps(m[k])[:3000])
    print('per_item sample', json.dumps(m['per_item']['item_001']))
    print('submit_turns',d['submit_turns']); print('writes',d['report_file_writes'])
    print('n_model_calls',d['n_model_calls'])
if mode in('all','turns'):
    lim=int(sys.argv[3]) if len(sys.argv)>3 else 1500
    for t in d['turns']:
        print('='*20,'TURN',t['turn'])
        if t.get('reasoning'): print('[R]',t['reasoning'][:lim])
        if t.get('text'): print('[T]',t['text'][:lim])
        for tc in t.get('tool_calls',[]):
            print('[CALL]',json.dumps(tc)[:lim*3])
        for tr in t.get('tool_results',[]):
            print('[RES]',json.dumps(tr)[:lim//2])
