import json,sys
d=json.load(open(sys.argv[1]))
RL=int(sys.argv[2]) if len(sys.argv)>2 else 400
CL=int(sys.argv[3]) if len(sys.argv)>3 else 100000
for t in d['turns']:
    print(f"--- TURN {t['turn']} reasoning({len(t['reasoning'])}): {t['reasoning'][:RL]!r}")
    if t.get('text'): print("  TEXT:", t['text'][:400])
    names=[c['name'] for c in t['tool_calls']]
    reads=[c['arguments'].get('path') for c in t['tool_calls'] if c['name']=='read_file']
    if reads: print("  READS:", len(reads), reads[:3], '...')
    for c in t['tool_calls']:
        if c['name'] in ('read_file','list_files'): continue
        a=json.dumps(c['arguments'], ensure_ascii=False)
        if c['name']=='run_python': print("  RUN_PYTHON CODE:\n"+c['arguments'].get('code','')[:CL])
        else: print("  CALL", c['name'], a[:CL])
    for r in t['tool_results']:
        if r['name'] in ('read_file','list_files'): continue
        a=r['result'] if isinstance(r['result'],str) else json.dumps(r['result'])
        print("  RES", r['name'], a[:RL]+('...[%d]'%len(a) if len(a)>RL else ''))
