import json,sys
d=json.load(open(sys.argv[1]))
m=d['mechanical_v1']
print('PROTOCOL:',d['protocol'][:300])
print('MECH:',json.dumps({k:v for k,v in m.items() if k!='per_item'}))
print('PER_ITEM sample:',json.dumps(list(m['per_item'].items())[:2]))
print('WRITES:',json.dumps(d['report_file_writes']))
print('SUBMIT_TURNS:',d['submit_turns'])
print('SCORES:',{k:v for k,v in d['submitted_report']['scores'].items()})
print('META:',d['submitted_report']['metadata'])
for t in d['turns']:
  print('=== TURN',t['turn'])
  if t.get('reasoning'): print('R:',t['reasoning'][:1500])
  if t.get('text'): print('T:',t['text'][:1500])
  for c in t.get('tool_calls',[]):
    print('CALL:',json.dumps(c)[:6000] if c.get('name')!='run_python' and 'code' not in json.dumps(c) else '')
    a=c.get('arguments',c.get('args',{}))
    if isinstance(a,str):
      try: a=json.loads(a)
      except: pass
    if isinstance(a,dict) and 'code' in a:
      print('NAME:',c.get('name')); print(a['code'])
  for r in t.get('tool_results',[]):
    s=r if isinstance(r,str) else json.dumps(r)
    print('RES:',s[:int(sys.argv[2]) if len(sys.argv)>2 else 600])
