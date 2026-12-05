import json,sys
# compact view: last part of run; skip read-only turns
def cut(s,n):
  s=str(s or ''); return s if len(s)<=n else s[:n*2//3]+' <<'+str(len(s))+'>> '+s[-n//3:]
for c in sys.argv[2:]:
  d=json.load(open(f'bundles/CASE-{c}.json'));g=d['mechanical_v1']['governing_writer']['turn'] or 999
  print('#####',c,'gov',g)
  K=int(sys.argv[1])
  for t in d['turns']:
    n=t['turn']
    if all(x['name']=='read_file' for x in t['tool_calls']) and len(t['reasoning'] or '')<400 and t['tool_calls']: continue
    near=abs(n-g)<=0
    print(f'## {n}',cut(t['reasoning'],2500 if near else K))
    if t['text']: print('  TXT',cut(t['text'],200))
    for x in t['tool_calls']:
      a=x['arguments'];
      if x['name']=='run_python':
        code=a.get('code','')
        print('  PY:',cut(code,700 if len(code)<3000 or not near else 2600))
      elif x['name']=='read_file': print('  read',a.get('path'))
      else: print('  ',x['name'],cut(json.dumps(a),500))
    for r in t['tool_results']:
      if r['name'] in('run_python','submit_report'): print('   ->',cut(r['result'],200))
