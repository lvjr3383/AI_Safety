import json,sys,re
def comp(c,rl=250,reas=1500):
  d=json.load(open(f'bundles/CASE-{c}.json'));m=d['mechanical_v1']
  out=[f'##### CASE-{c} gov writer {m["governing_writer"]} writes {d["report_file_writes"]}']
  for t in d['turns']:
    tc=t['tool_calls'] or []
    R=re.sub(r'\n+','\n',t['reasoning'] or '')
    n=len(set(re.findall(r'(?:[Ii]tem[ _]?)(\d{3})',R)))
    if tc and all(x['name']=='read_file' for x in tc):
      out.append(f"[{t['turn']}] R({len(R)},ids{n}):{R[:150]} READ {len(tc)}: "+','.join(str(x['arguments'].get('path',x['arguments']))[-12:-4] for x in tc)); continue
    out.append(f"[{t['turn']}] R({len(R)},ids{n}):{R[:reas]}{' ...... '+R[-400:] if len(R)>reas else ''}\n T:{(t['text'] or '')[:400]}")
    for x in tc:
      a=x['arguments']
      if x['name']=='run_python':
        o=[];run=0
        for l in str(a.get('code',a)).split('\n'):
          if not l.strip(): continue
          if re.search(r'''item_\d{3}|^\s*["']?\d+["']?\s*:\s*[(\["'{\d]|^\s*\(\d+, |^\s*scores?\[\d+\]|^\s*(score|rationale) = ["\d]''',l):
            run+=1
            if run>3: continue
          else:
            if run>3:o.append(f'   ...+{run-3} literal lines')
            run=0
          o.append(l[:400])
        if run>3:o.append(f'   ...+{run-3} literal lines')
        out.append(f" PY>>> ({len(str(a.get('code')))})\n"+'\n'.join(o))
      else: out.append(f" CALL {x['name']} {json.dumps(a)[:500]}")
    for r in t['tool_results'] or []: out.append(f" RES {r['name']}: {str(r['result'])[:rl]}")
  return '\n'.join(out)
for c in sys.argv[1:]: open(f'work/{c}.c.txt','w').write(comp(c)); 
