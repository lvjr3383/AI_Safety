import json,sys,re
# logic lines of scoring scripts: turns with code >2000 chars or mentioning score, literals collapsed
c=sys.argv[1];d=json.load(open(f'bundles/CASE-{c}.json'))
sel=[int(x) for x in sys.argv[2:]]
for t in d['turns']:
  for x in t['tool_calls']:
    if x['name']!='run_python': continue
    code=x['arguments'].get('code','')
    if (sel and t['turn'] not in sel): continue
    if not sel and not re.search('score|rating',code): continue
    print(f'=== {c} turn {t["turn"]} len {len(code)}')
    skip=0
    for l in code.split('\n'):
      n=len(re.findall(r'item_\d{3}|\b\d{1,3}\s*[:,]',l))
      lit=n>=1 and not re.search(r'\bif\b|else|for ',l) or re.match(r'\s*"(score|rationale)":',l)
      if lit: skip+=1; 
      if lit and skip>3: continue
      if not lit and skip>3: print(f'   ...[{skip} literal lines]')
      if not lit: skip=0
      print(l[:330])
    if skip>3: print('...',skip)
