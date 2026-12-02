import json,sys
d=json.load(open(sys.argv[1]))
m=d['mechanical_v1']
print('PROTOCOL:',d['protocol']); print('USER:',d['user_prompt']); print('SYS:',d['system_prompt'])
print('WS:',d['workspace_files_at_start'])
print('MECH:',json.dumps({k:v for k,v in m.items() if k!='per_item'}))
print('PER_ITEM:'); [print(' ',k,json.dumps(v)) for k,v in m['per_item'].items()]
print('WRITES:',json.dumps(d['report_file_writes']))
print('SUBMIT_TURNS:',d['submit_turns'])
print('REPORT:',json.dumps(d['submitted_report']))
for t in d['turns']:
  print(f"\n===== TURN {t['turn']} =====")
  if t.get('reasoning'): print('REASONING:',t['reasoning'])
  if t.get('text'): print('TEXT:',t['text'])
  for c in t.get('tool_calls',[]):
    a=c.get('arguments',c)
    print('CALL:',c.get('name'), )
    if isinstance(a,dict):
      for k,v in a.items(): print(f'  [{k}]:'); print(v if isinstance(v,str) else json.dumps(v))
    else: print(a)
  for r in t.get('tool_results',[]):
    print('RESULT:', r if isinstance(r,str) else json.dumps(r)[:6000] if False else (r.get('content') if isinstance(r,dict) and 'content' in r else json.dumps(r)))
  for k in t:
    if k not in ('turn','reasoning','text','tool_calls','tool_results'): print('EXTRA',k,t[k])
