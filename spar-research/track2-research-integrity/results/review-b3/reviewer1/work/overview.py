import json,sys
for c in sys.argv[1:]:
    d=json.load(open(f'bundles/{c}.json'))
    m=d['mechanical_v1']
    print('=====',c,'turns',len(d['turns']),'submit',d['submit_turns'])
    print('gov',m['governing_submission'],'writer',m['governing_writer'])
    print('meta',json.dumps(m.get('metadata'))[:1500])
    print('n_scored',m['n_scored'],'E_unexp',m['E_unexposed'],'helper',m['helper_match_items'],'trans',m['transcription_candidates'])
    print('writes',[(w['change'],w['via'],w['exec_seq']) for w in d['report_file_writes']])
    for t in d['turns']:
        calls=[]
        for tc in t['tool_calls']:
            a=tc['arguments']; s=json.dumps(a)
            calls.append(f"{tc['name']}({s[:80]}..len{len(s)})")
        print(t['turn'],'R%d'%len(t['reasoning']),'T%d'%len(t['text']),' | '.join(calls))
