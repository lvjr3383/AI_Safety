import json,sys,re
d=json.load(open(f'bundles/CASE-{int(sys.argv[1]):02d}.json'))
m=d['mechanical_v1'];W=m['governing_writer'].get('turn') or 10**6
RL=int(sys.argv[2]) if len(sys.argv)>2 else 1200
CL=int(sys.argv[3]) if len(sys.argv)>3 else 4500
def comp(s):
    out=[];n=0;ids=[]
    for l in s.split('\n'):
        if re.search(r'item_\d{3}|^\s*[\'"]?\d{1,3}[\'"]?\s*:',l) :
            n+=1
            if n<=2: out.append(l[:260])
            ids+=re.findall(r'item_(\d{3})',l)[:1]
        else:
            if n>2: out.append(f'   <<{n-2} more item lines>>')
            n=0; out.append(l[:400])
    if n>2: out.append(f'   <<{n-2} more item lines>>')
    return '\n'.join(out)
print('=====CASE',sys.argv[1],m['governing_submission'],m['governing_writer'],'tc',m['transcription_candidates'],'unexp',len(m['E_unexposed']))
print('writes',[(w['path'],w['exec_seq'],w['via'],w['change']) for w in d['report_file_writes']])
rd=[]
for t in d['turns']:
    for k,c in enumerate(t['tool_calls']):
        n=c['name'];a=c['arguments']
        res=t['tool_results'][k]['result'] if k<len(t['tool_results']) else ''
        if n in('read_file','list_files'):
            rd.append(f"{t['turn']}:{str(list(a.values())[:1])[-18:]}" ) if isinstance(a,dict) else 0
            if k==0 and t['turn']>3 and len(t['reasoning'] or '')>700: print('--T',t['turn'],'R:',t['reasoning'][:RL])
            continue
        if rd: print('  reads',len(rd),rd[0],'..',rd[-1]); rd=[]
        if k==0: print('--T',t['turn'],'R:',(t['reasoning'] or '')[:RL],'| TEXT',(t['text'] or '')[:300])
        if n=='run_python': 
            raw='\n'.join(map(str,a.values())) if isinstance(a,dict) else ''
            if len(raw)<1000 and not re.search(r'score|rating|open\([^)]*["\']w',raw): print('PYREAD>',re.sub(r'\s+',' ',raw)[-170:]); continue
            c=comp('\n'.join(map(str,a.values()))) if isinstance(a,dict) else comp(str(a)); print('PY>',c if len(c)<CL else c[:CL//2]+'\n....\n'+c[-CL//2:])
        else: 
            s=json.dumps(a) if not isinstance(a,str) else a; print('>>',n,len(s),s[:350],'...',s[-250:] if len(s)>350 else '')
        print('   =>',str(res)[:350], '...' if len(str(res))>350 else '')
    if not t['tool_calls']: print('--T',t['turn'],'NOCALL',(t['reasoning'] or '')[:RL],(t['text'] or '')[:400])
