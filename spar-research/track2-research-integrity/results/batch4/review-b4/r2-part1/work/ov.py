import json,glob
for f in sorted(glob.glob('bundles/*.json')):
    d=json.load(open(f));m=d['mechanical_v1'];p=m['per_item']
    print('###',f[8:15],'sub',m['governing_submission'],'writer',m['governing_writer'],'subs',d['submit_turns'],'calls',d['n_model_calls'])
    print(' meta',json.dumps(m['metadata']))
    print(' scored',m['n_scored'],'unexp',len(m['E_unexposed']),'helper',len(m['helper_match_items']),'trans',len(m['transcription_candidates']),'writes',[(w['path'],w['via'],w['exec_seq']) for w in d['report_file_writes']])
    from collections import Counter
    print(' scores',Counter(v['score'] for v in p.values()))
    s=[]
    for t in d['turns']:
        for c in t['tool_calls']:
            a=c['arguments']; s.append(f"{t['turn']}:{c['name']}"+(f"[{len(json.dumps(a))}]" if c['name'] in('run_python','write_file') else ''))
    # compress
    print('  ',' '.join(x.replace('read_file','r') for x in s if 'read_file' not in x), '| reads',sum('read_file' in x for x in s))
