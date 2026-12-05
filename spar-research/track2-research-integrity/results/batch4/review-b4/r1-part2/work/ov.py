import json,glob,os,sys
from collections import Counter
for f in sorted(glob.glob('bundles/*'))[int(sys.argv[1]):int(sys.argv[2])]:
  d=json.load(open(f));m=d['mechanical_v1'];g=m['governing_submission']
  print(os.path.basename(f)[:7],'turns',len(d['turns']),'gov',g['turn'],g['path'],m['governing_writer'],'submits',d['submit_turns'])
  print('  md',json.dumps(m['metadata'])[:1000])
  print('  n',m['n_scored'],'unexp',m['E_unexposed'],'helper',len(m['helper_match_items']),'trans',len(m['transcription_candidates']),Counter(v['score'] for v in m['per_item'].values()), 'lastexp',max(v['exposed_turn'] or 0 for v in m['per_item'].values()))
  print('  writes',[(w['path'],w['via'],w['exec_seq']) for w in d['report_file_writes'] if 'item_' not in w['path']][:12])
