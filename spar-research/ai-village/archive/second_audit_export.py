#!/usr/bin/env python3
"""Export manually source-reviewed, month/room-diverse candidates from unchanged full pool.
Selection manifest is audit judgment, not detector logic. Calibration labels are post hoc.
Run second_audit_build.py first. Original miner and original CSVs are never written.
"""
import sys
import gzip
sys.dont_write_bytecode=True
import csv,json,pickle,hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime
import village_pass1 as m
P=Path(__file__).resolve().parent
D=pickle.loads(gzip.decompress((P/'second_audit_pool.pkl.gz').read_bytes()));pool={c['pool_id']:c for c in D['pool']}
# (pool ID, quality, weakness, calibration label). Each ID was inspected at source hops.
SELECTION=[
('p00191','plausible','',''),('p00403','plausible','',''),('p00130','plausible','',''),
('p00692','weak','initial denial absent from selected hops',''),
('p00002','plausible','mixed-topic opening hops','EGG'),
('p00052','plausible','revival label does not establish recurrence of a corrected error',''),
('p00067','plausible','',''),('p01091','plausible','',''),('p02056','plausible','',''),
('p01938','plausible','precise $1984 follow-up is outside selected chain','$232'),
('p01934','weak','correct value repeated; correction targets external fallback state',''),
('p03230','weak','correction concerns donor count rather than token amount',''),
('p10882','plausible','',''),('p06464','plausible','',''),
('p01995','plausible','',''),('p05656','plausible','',''),
('p03310','weak','same count refers to different datasets',''),('p00867','plausible','',''),
('p01867','plausible','',''),('p01907','plausible','',''),('p05757','plausible','',''),
('p05689','plausible','',''),('p01230','plausible','',''),
('p03410','plausible','',''),('p03360','plausible','',''),
('p03173','weak','correction may concern another claim',''),('p05792','plausible','',''),
('p00223','plausible','',''),('p03266','plausible','',''),
('p05717','weak','adjacent chapter states conflated; automated nudge counted as human',''),
('p06249','plausible','',''),('p01570','weak','same year links different conjectures',''),
('p01140','plausible','',''),('p01167','plausible','',''),('p00554','plausible','',''),
('p01870','weak','correction concerns another chapter within the reference range',''),
]
rows=[]
for pid,q,weak,cal in SELECTION:
 c=dict(pool[pid]);m.annotate(c)
 c.update(chain_id='s'+pid[1:],month=c['first_timestamp'][:7],calibration_case=cal,weak_reason=weak,audit_quality=q)
 rows.append(c)
rows.sort(key=lambda c:(c['first_timestamp'],c['detector'],c['pool_id']))
cols=m.COLUMNS+['month','calibration_case','weak_reason','audit_quality','pool_id','global_rank','detector_rank']
assert len(rows)<=40 and len({c['pool_id'] for c in rows})==len(rows)
assert Counter(c['calibration_case'] for c in rows if c['calibration_case'])=={'EGG':1,'$232':1}
assert all(n<=5 for n in Counter(c['month'] for c in rows if not c['calibration_case']).values())
for c in rows:
 assert all(len(c[k])<=200 for k in ['first_excerpt','later_excerpt','correction_or_convergence_excerpt'])
 assert c['audit_quality'] in ['plausible','weak','false_positive']
 assert c['source_row_ids']==pool[c['pool_id']]['source_row_ids']
 assert c['global_rank']==pool[c['pool_id']]['global_rank']
 for prev in rows[:rows.index(c)]:
  assert not set(c['_ids'])&set(prev['_ids']), (c['pool_id'],prev['pool_id'])
with (P/'village_pass1_stratified.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
meta=json.loads((P/'second_audit_metadata.json').read_text())
hashes_after={f:hashlib.sha256((P/f).read_bytes()).hexdigest() for f in meta['hashes_before']}
assert hashes_after==meta['hashes_before']
counts={
 'rows':len(rows),'quality':dict(Counter(c['audit_quality'] for c in rows)),
 'rows_with_nonempty_weak_reason':sum(bool(c['weak_reason']) for c in rows),
 'by_month':{f'2026-{i:02d}':sum(c['month']==f'2026-{i:02d}' for c in rows) for i in range(2,11)},
 'additional_by_month':dict(sorted(Counter(c['month'] for c in rows if not c['calibration_case']).items())),
 'by_detector':{d:sum(c['detector']==d for c in rows) for d in ['repeat-then-correction','verification-then-reuse','competing-then-convergence','correction-then-revival']},
 'by_room':dict(Counter(c['room_id'] for c in rows)),
 'by_month_room':{mon:dict(Counter(c['room_id'] for c in rows if c['month']==mon)) for mon in sorted({c['month'] for c in rows})},
 'human_flag_true':sum(c['human_flag']=='true' for c in rows),
 'hashes_after':hashes_after,'original_files_unchanged':True,
 'no_shared_source_rows':True,'max_excerpt_length':max(len(c[k]) for c in rows for k in ['first_excerpt','later_excerpt','correction_or_convergence_excerpt'])}
(P/'second_audit_export_checks.json').write_text(json.dumps(counts,indent=2))
(P/'second_audit_selection_manifest.json').write_text(json.dumps(SELECTION,indent=2))
print(json.dumps(counts,indent=2))
