import json,sys
L=int(sys.argv[2]) if len(sys.argv)>2 else 600
d=json.load(open(f'bundles/CASE-{int(sys.argv[1]):02d}.json'))
m=d['mechanical_v1']
print('=====CASE',sys.argv[1]);print({k:v for k,v in m.items() if k!='per_item'});print(d['report_file_writes'],d['submit_turns'],d['n_model_calls'])
skip=0
for t in d['turns']:
    tc=t['tool_calls']
    r=t['reasoning'] or ''
    out=[]
    for c in tc:
        a=c['arguments']
        if isinstance(a,dict) and c['name']=='run_python': out.append('PY:\n'+'\n'.join(map(str,a.values())))
        else: out.append(c['name']+' '+json.dumps(a)[:3000])
    if not any(c['name'] in('run_python','write_file','submit_report') for c in tc) and len(r)<250 and t['turn']>4 and all(c['name']=='read_file' for c in tc) and tc:
        print('T',t['turn'],out[0][:80], '|',r[:80]);continue
    print('--T',t['turn'],'R:',r[:L*3], '| TEXT:',(t['text'] or '')[:400])
    for o in out: print(o if len(o)<5000 else o[:3000]+'\n.....\n'+o[-2000:])
    for x in t['tool_results']: print('  =>',str(x['result'])[:L])
