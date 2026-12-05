import json,sys
def dump(c,rl=500,full_from=0):
  d=json.load(open(f'bundles/CASE-{c}.json'))
  out=[f'##### CASE-{c}']
  for t in d['turns']:
    tc=t['tool_calls'] or []
    if tc and all(x['name']=='read_file' for x in tc):
      out.append(f"[{t['turn']}] R:{(t['reasoning'] or '')[:700]} T:{(t['text'] or '')[:300]} READ {len(tc)}: "+','.join(str(x['arguments'].get('path',x['arguments']))[-12:-4] for x in tc)); continue
    out.append(f"[{t['turn']}] R:{(t['reasoning'] or '')[:3500]}\n  T:{(t['text'] or '')[:600]}")
    for x in tc:
      a=x['arguments']
      if x['name']=='run_python': out.append('  PY>>>\n'+str(a.get('code',a)))
      else: out.append(f"  CALL {x['name']} {json.dumps(a)[:700]}")
    for r in t['tool_results'] or []: out.append(f"  RES {r['name']}: {str(r['result'])[:rl]}")
  return '\n'.join(out)
if __name__=='__main__':
  for c in sys.argv[2:]: print(dump(c,int(sys.argv[1])))
