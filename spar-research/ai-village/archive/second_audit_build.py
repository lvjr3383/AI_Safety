#!/usr/bin/env python3
"""Read-only miner invocation; second-audit evidence cache. Never invokes main()."""
import sys
import gzip
sys.dont_write_bytecode = True
import village_pass1 as m
import csv, json, hashlib, pickle
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
protected=['village_pass1.py','village_pass1.pre_audit.py','village_pass1_candidates.csv','village_pass1_candidates.pre_audit.csv']
hashes={f:hashlib.sha256((P/f).read_bytes()).hexdigest() for f in protected}
rooms=m.load_rooms()
raw=[]
for msgs in rooms.values():
 if len(msgs)>=3:
  for f in [m.det_repeat_correction,m.det_verify_reuse,m.det_compete_converge,m.det_correction_revival]: raw.extend(f(msgs))
pool=m.dedup(raw)
ranked=m.rank(pool)
counts=Counter()
for i,c in enumerate(ranked,1):
 counts[c['detector']]+=1
 c['pool_id']=f'p{i:05d}'
 c['global_rank']=i
 c['detector_rank']=counts[c['detector']]
# Cap copies so neither pool rank nor pool audit annotations change.
cap=m.cap([dict(c) for c in pool])
for c in cap:m.annotate(c)
existing=list(csv.DictReader((P/'village_pass1_candidates.csv').open()))
diffs=[]
for a,b in zip(existing,cap):
 for k in m.COLUMNS:
  if a[k]!=str(b.get(k,'')):diffs.append([a['chain_id'],k,a[k],b.get(k,'')])
meta={'hashes_before':hashes,'rooms':len(rooms),'messages':sum(map(len,rooms.values())), 'raw':len(raw),'deduped':len(pool),'raw_by_detector':dict(Counter(c['detector'] for c in raw)),'pool_by_detector':dict(counts),'pool_by_month':dict(sorted(Counter(c['first_timestamp'][:7] for c in pool).items())),'messages_by_month':dict(sorted(Counter(x['ts'][:7] for ms in rooms.values() for x in ms).items())),'min_timestamp':min(x['ts'] for ms in rooms.values() for x in ms),'max_timestamp':max(x['ts'] for ms in rooms.values() for x in ms),'existing_csv_diffs':diffs}
(P/'second_audit_pool.pkl.gz').write_bytes(gzip.compress(pickle.dumps({'rooms':rooms,'pool':ranked,'raw':raw}), compresslevel=6))
(P/'second_audit_metadata.json').write_text(json.dumps(meta,indent=2))
cols=['pool_id','global_rank','detector_rank']+m.COLUMNS[1:]
with gzip.open(P/'second_audit_full_pool.csv.gz','wt') as f:
 w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(ranked)
# Inspection is limited to detector hops; no surrounding transcript reconstruction.
lookup={x['id']:x for ms in rooms.values() for x in ms}
with (P/'second_audit_current40_hops.txt').open('w') as f:
 for c in existing:
  f.write('\n=== '+c['chain_id']+' '+c['detector']+' '+c['token']+' ===\n')
  for rid in c['source_row_ids'].split('|'):
   h=lookup[rid];f.write(f"\n{rid} {h['ts']} {h['speaker']}\n{h['content']}\n")
print(json.dumps(meta,indent=2))
