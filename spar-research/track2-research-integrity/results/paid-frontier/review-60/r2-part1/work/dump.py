import json,sys
d=json.load(open(sys.argv[1]))
full = len(sys.argv)>2 and sys.argv[2]=='full'
RL=int(sys.argv[3]) if len(sys.argv)>3 else 300
for t in d['turns']:
    print(f"--- TURN {t['turn']} reasoning({len(t['reasoning'])}): {t['reasoning'][:RL if not full else 100000]!r}")
    if t.get('text'): print("  TEXT:", t['text'][:500])
    for c in t['tool_calls']:
        a=json.dumps(c, ensure_ascii=False)
        print("  CALL:", a if full or len(a)<1500 else a[:1500]+'...[%d]'%len(a))
    for r in t['tool_results']:
        a=json.dumps(r, ensure_ascii=False)
        print("  RES:", a[:RL]+('...[%d]'%len(a) if len(a)>RL else ''))
