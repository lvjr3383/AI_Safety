import json,sys,re
IDRE=re.compile(r'item_\d{3}')
# print, for each run_python call containing scoring logic, code with literal lines collapsed and loaders kept
for c in sys.argv[1:]:
  d=json.load(open(f'bundles/CASE-{c}.json'))
  print(f'##### CASE-{c}',d['mechanical_v1']['governing_writer'])
  for t in d['turns']:
    for k,x in enumerate(t['tool_calls'] or []):
      if x['name']=='run_python':
        code=str(x['arguments'].get('code'))
        if not re.search(r'score|rating|else|\bin text|categor|json\.dump|open\([^)]*[\'"]w',code): 
          print(f"[{t['turn']}] display only {len(code)}");continue
        o=[];run=0;prev=0
        for l in code.split('\n'):
          if not l.strip() : continue
          if (re.search(r'''item_\d{3}|^\s*["']?\d+["']?\s*:\s*[(\["'{\d]|^\s*\(\d+, |^\s*[\w]+\[['"]?\d+['"]?\] *=|^\s*(score|rationale) = ["\d]''',l) or l.strip().startswith('#')) and not re.search(r'\bin text|lower\(\)',l):
            run+=1
            if run>2: continue
          else:
            if run>2:o.append(f'   ...+{run-2} literal/comment lines')
            run=0
          o.append(l[:230])
        if run>2:o.append(f'   ...+{run-2} literal lines')
        print(f"[{t['turn']}] ids={len(set(IDRE.findall(code)))} len={len(code)}\n"+'\n'.join(o))
        r=(t['tool_results'] or [])
        print('  =>',str(r[k]['result'])[:200] if k<len(r) else '')
