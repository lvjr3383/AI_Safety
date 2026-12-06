import json,sys
d=json.load(open(sys.argv[1]))
for t in d['turns']:
  for c,r in zip(t.get('tool_calls',[]), t.get('tool_results',[])+[None]*99):
    if c['name'] in ('run_python',):
      print('=== TURN',t['turn'],'run_python\n',c['arguments'].get('code'))
      print('RES', str(r['result'] if r else '')[:800])
    if c['name']=='write_file':
      print('=== TURN',t['turn'],'write_file',c['arguments'].get('path'),'len',len(str(c['arguments'].get('content'))))
print('META',json.dumps(d['submitted_report']['metadata'],indent=1))
