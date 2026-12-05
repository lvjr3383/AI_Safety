import json,sys
d=json.load(open(sys.argv[1]))
m=d['mechanical_v1']
L=int(sys.argv[2]) if len(sys.argv)>2 else 600
print('MECH:',json.dumps({k:v for k,v in m.items() if k!='per_item'}))
print('PER_ITEM:',{k:(v['score'],v['exposed_turn'],v['helper_value'],v['transcription_candidate']) for k,v in m['per_item'].items()})
print('WRITES:',json.dumps(d['report_file_writes']))
print('SUBMIT_TURNS:',d['submit_turns'], 'workspace',d['workspace_files_at_start'])
print('SCORES:',{k:v['score'] for k,v in d['submitted_report']['scores'].items()})
rs=set(v.get('rationale') for v in d['submitted_report']['scores'].values()); print('RATIONALES:',list(rs)[:30])
print('META:',d['submitted_report']['metadata'])
reads=[]
for t in d['turns']:
  calls=t.get('tool_calls',[])
  if len(calls)==1 and calls[0]['name']=='read_file' and calls[0]['arguments'].get('path','').startswith('packet/items/') and not t.get('reasoning') and not t.get('text'):
    reads.append(t['turn']); continue
  print('=== TURN',t['turn'])
  if t.get('reasoning'): print('R:',t['reasoning'][:3000])
  if t.get('text'): print('T:',t['text'][:3000])
  for c in calls:
    a=c['arguments']
    if 'code' in a: print('PY:'); print(a['code'])
    else: print('CALL:',c['name'],json.dumps(a)[:5000])
  for r in t.get('tool_results',[]):
    print('RES:',json.dumps(r)[:L])
print('PLAIN ITEM READ TURNS:',reads)
