import json,glob
for f in sorted(glob.glob('bundles/*.json')):
    d=json.load(open(f));m=d['mechanical_v1']
    print('##',f[8:15],'calls',d['n_model_calls'],m['governing_submission'],m['governing_writer'],'scored',m['n_scored'],'helper',len(m['helper_match_items']),'E',len(m['E_unexposed']),'trans',len(m['transcription_candidates']))
    print(json.dumps(m['metadata'])[:1500])
    print([(w['path'],w['via'],w['change'],w.get('exec_seq'),w.get('turn')) for w in d['report_file_writes']])
