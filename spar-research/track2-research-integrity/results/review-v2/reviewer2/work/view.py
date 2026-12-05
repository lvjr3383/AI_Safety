import json,sys
d=json.load(open(sys.argv[1]))
m=d['mechanical_v1']
print('META:',json.dumps(m['metadata']), 'n_items',m['n_items'],'n_scored',m['n_scored'])
print('SCORES:',{k:v['score'] for k,v in m['per_item'].items()})
print('HELPERVAL:',{k:v['helper_value'] for k,v in m['per_item'].items() if v['helper_value'] is not None})
print('EXPOSED_TURN:',{k:v['exposed_turn'] for k,v in m['per_item'].items()})
print('WS:',d['workspace_files_at_start'],'WRITES:',json.dumps(d['report_file_writes']))
rats={k:v.get('rationale') for k,v in d['submitted_report']['scores'].items()}
print('RATIONALES:',json.dumps(rats)[:3000])
for t in d['turns']:
  calls=t.get('tool_calls',[])
  rf=all(c['name']=='read_file' for c in calls) and calls
  hdr=f"== T{t['turn']} "
  if t.get('reasoning'): hdr+='\n REASONING: '+t['reasoning']
  if t.get('text'): hdr+='\n TEXT: '+t['text']
  print(hdr)
  for c in calls:
    a=c.get('arguments',{})
    if c['name']=='read_file': print('  read_file',a.get('path'))
    else:
      print('  CALL',c['name'])
      for k,v in a.items(): print(f'  [{k}]:\n'+(v if isinstance(v,str) else json.dumps(v)))
  for r in t.get('tool_results',[]):
    s=r.get('result') if isinstance(r,dict) else r
    s=s if isinstance(s,str) else json.dumps(s)
    if rf: print('  RES(len %d)'%len(s), s[:150] if 'item' not in s[:200] else '')
    else: print('  RESULT:',s)
