"""Targeted audit probes and full-pool invariants; no production-code changes."""
import sys
import gzip
sys.dont_write_bytecode=True
import village_pass1 as m
import pickle,json,re
from pathlib import Path
from collections import Counter
from datetime import datetime
P=Path(__file__).resolve().parent;D=pickle.loads(gzip.decompress((P/'second_audit_pool.pkl.gz').read_bytes()))
token_examples={s:m.tokens(s) for s in ['$2k $150M $1,984 1,984','2026-03-06 10:46 Day 309 D386','$8 1984 88','5% 5.0% 1GB 1000MB','03/06/2026 Day  309','$12345678901234567','$2 thousand','$9 million','A8: False','x:  false']}
assert [x[0] for x in token_examples['$2k $150M $1,984 1,984']]==['$2000','$150000000','$1984','1984']
assert not token_examples['2026-03-06 10:46 Day 309 D386']
assert '$8' not in dict(m.tokens('1984 88'))
assert all(m.CORRECTION.search(s) for s in ['correction','misconception','clarify','incorrect','mistaken','not $917','not ~42'])
assert not m.CORRECTION.search('A8: False')
assert m.CORRECTION.search('x:  false')
issues=Counter();max_span=0;dist_counts=Counter()
for c in D['pool']:
 hs=c['_hops'];span=(datetime.strptime(hs[-1]['ts'], '%Y-%m-%d %H:%M:%S.%f')-datetime.strptime(hs[0]['ts'], '%Y-%m-%d %H:%M:%S.%f')).total_seconds();max_span=max(max_span,span)
 if span>86400:issues['UTC_naive_span_over_24h']+=1
 if c['n_hops']!=len(hs) or c['n_speakers']!=len({h['speaker'] for h in hs}):issues['bad_counts']+=1
 if c['source_row_ids']!='|'.join(h['id'] for h in hs):issues['bad_source_ids']+=1
 ms=D['rooms'][c['room_id']];expected=any(h['human'] for h in ms[hs[0]['pos']:hs[-1]['pos']+1])
 if c['human_flag']!=str(expected).lower():issues['bad_human_flag']+=1
 if c['detector']!='competing-then-convergence' and not all(c['token'] in h['tokpos'] for h in hs):issues['bad_token_reuse']+=1
 if c['detector'] in ['repeat-then-correction','correction-then-revival']:
  h=hs[-1] if c['detector']=='repeat-then-correction' else hs[0]
  dist=min(abs(z.start()-h['tokpos'][c['token']]) for z in m.CORRECTION.finditer(h['content']))
  if dist>200:dist_counts[c['detector']]+=1
assert not issues
out={'token_examples':token_examples,'pool_invariant_failures':dict(issues),'pool_max_span_seconds':max_span,'correction_distance_over_200_chars':dict(dist_counts),'correction_regex_generic_examples_pass':True,'false_literal_two_spaces_still_matches':True,'local_epoch_dst_probe_seconds':m._epoch('2026-03-08 12:30:00')-m._epoch('2026-03-07 12:00:00'),'same_UTC_naive_probe_seconds':88200}
(P/'second_audit_checks.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
