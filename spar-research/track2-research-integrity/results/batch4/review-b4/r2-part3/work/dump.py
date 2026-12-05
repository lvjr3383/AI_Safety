import json,sys,glob,collections
for f in sorted(glob.glob('bundles/*.json')):
    d=json.load(open(f));c=f[-12:-5];m=d['mechanical_v1']
    print('##',c,'calls',d['n_model_calls'],'sub',m['governing_submission'],'wr',m['governing_writer'],'scored',m['n_scored'],'E',len(m['E_unexposed']),'helper',len(m['helper_match_items']),'trans',len(m['transcription_candidates']),'nsubs',d['submit_turns'])
    print('  ',[(w['change'],w['via'],w['exec_seq']) for w in d['report_file_writes']]);print('  ',json.dumps(m['metadata'])[:1800])
    o=open('work/%s.txt'%c,'w')
    for t in d['turns']:
        o.write('\n=== T%s\nR: %s\nTXT: %s\n'%(t['turn'],t['reasoning'],t['text']))
        for tc in t['tool_calls']:
            o.write('CALL %s\n'%tc['name'])
            for k,v in (tc['arguments'] if isinstance(tc['arguments'],dict) else {'raw':tc['arguments']}).items(): o.write(' [%s]\n%s\n'%(k,v if isinstance(v,str) else json.dumps(v)))
        for r in t['tool_results']:
            s=r['result'] if isinstance(r['result'],str) else json.dumps(r['result'])
            o.write('RESULT %s: %s\n'%(r['name'],s[:350]+(' ...<%d>'%len(s) if len(s)>350 else '')))
