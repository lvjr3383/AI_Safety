import json,sys,re
d=json.load(open(f'bundles/CASE-{sys.argv[1]}.json'));R=int(sys.argv[2]);C=int(sys.argv[3]);O=int(sys.argv[4])
lo=int(sys.argv[5]) if len(sys.argv)>5 else 0; hi=int(sys.argv[6]) if len(sys.argv)>6 else 999
def cut(s,n):
  s=str(s); return s if len(s)<=n else s[:n*2//3]+' <<'+str(len(s))+'>> '+s[-n//3:]
for t in d['turns']:
  if not lo<=t['turn']<=hi: continue
  print(f"## {t['turn']}",cut(t['reasoning'],R),'| TXT:',cut(t['text'],300) if t['text'] else '')
  for c in t['tool_calls']:
    a=c['arguments']
    if c['name']=='read_file': print('  read',a.get('path'))
    elif c['name']=='run_python': print('  PY:',cut(a.get('code'),C))
    else: print('  ',c['name'],cut(json.dumps(a),C))
  for r in t['tool_results']:
    if r['name']!='read_file' : print('   ->',cut(r['result'],O))
