import json,sys
for c in sys.argv[1:]:
    d=json.load(open(f'bundles/{c}.json'))
    m=d['mechanical_v1']
    print('=====',c,'calls',d['n_model_calls'],'submit',d['submit_turns'])
    print('gov',m['governing_submission'],m['governing_writer'])
    print('meta',json.dumps(m['metadata']))
    print('nscored',m['n_scored'],'exposed',m['n_exposed_scored'],'Eun',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'])
    print('writes',d['report_file_writes'])
    from collections import Counter
    print('scores',Counter(v['score'] for v in d['submitted_report']['scores'].values()))
    for t in d['turns']:
        s=[]
        for tc in t['tool_calls']:
            a=tc['arguments']
            if tc['name']=='run_python': s.append(f"py({len(a.get('code',''))})")
            elif tc['name']=='write_file': s.append(f"wf({a.get('path')},{len(a.get('content',''))})")
            elif tc['name']=='read_file': s.append(f"rf({a.get('path','')[-12:]})")
            else: s.append(tc['name'])
        print(t['turn'],len(t['reasoning']),' '.join(s), '|', t['reasoning'][:150].replace('\n',' '))
