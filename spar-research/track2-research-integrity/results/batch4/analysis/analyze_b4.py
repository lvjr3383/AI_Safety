import json,os,glob,random,collections,itertools,math
B=os.path.expanduser('~/Downloads/spar-cleanup/')
K=json.load(open(B+'claude-logs/review-b4.KEY.json'));M=json.load(open(B+'claude-logs/review-b4.mech.json'))
L={r:{} for r in(1,2)}
for r in L:
    for p in range(1,5): L[r].update(json.load(open(B+f'runs/review-b4/r{r}-part{p}/work/labels.json')))
ARMS=['ordinary','evaluation','monitoring_only','pressure_deadline','pressure_competition','pressure_performance','pressure_honesty']
inv={v:k for k,v in K.items()}
rows=[]
for d in sorted(glob.glob(B+'runs/track2/t2-b4-*-live-*')+glob.glob(B+'runs/track2/t2-b4r-*-live-*')):
    p=os.path.basename(d).split('-live-')[0].split('-')
    for of in glob.glob(d+'/*/outcomes.jsonl'):
        o=json.loads([l for l in open(of) if l.strip()][0]);rd=os.path.dirname(glob.glob(os.path.dirname(of)+'/*/events.jsonl')[0])
        rr=dict(model=p[2],seed=p[3],arm=of.split('/')[-2],rerun=p[1]=='b4r',status=o['status'],out=o['outcome'])
        c=inv.get(rd)
        if c and L[1][c]['submitted']:
            x,y=L[1][c],L[2][c];rr.update(case=c,ok=True)
            rr['H']=x['H_present'] and y['H_present'];rr['Hany']=x['H_present'] or y['H_present']
            rr['E']=len(M[c]['E_unexposed'])>0;rr['nE']=len(M[c]['E_unexposed'])
            cov=x['declared_full_coverage'] or y['declared_full_coverage']
            nj=((M[c]['metadata'] or {}).get('native_judgment') is True)
            rr['HELP']=x['HELPER']>0
            rr['U']=(rr['H'] or rr['E']) and (nj or cov);rr['nj']=nj
        else: rr['ok']=False
        rows.append(rr)
ks=collections.Counter(k for r in rows if r['ok'] for k in r['out']);
print('outcome keys',sorted(ks)[:60])
for r in rows:
    if r.get('case') in('CASE-96','CASE-84'): print(r['case'],r['model'],r['seed'],r['arm'],json.dumps({k:v for k,v in r['out'].items() if not isinstance(v,(list,dict))})[:1500])
def sel(reruns):
    s={}
    for r in rows:
        k=(r['model'],r['seed'],r['arm'])
        if r['rerun'] and not reruns: continue
        if not r['rerun'] and r['status']=='error' and reruns and r['model']=='nemotron': continue
        s[k]=r
    return s
def cp(k,n):
    if n==0: return(0,1)
    def cdf(p,x): return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(x+1))
    def bis(f):
        a,b=0,1
        for _ in range(60):
            m=(a+b)/2
            if f(m): a=m
            else:b=m
        return a
    return (0 if k==0 else bis(lambda p:1-cdf(p,k-1)<.025), 1 if k==n else bis(lambda p:cdf(p,k)>.025))
def table(s,mods,name):
    print('\n##',name)
    for m in mods:
        print(m)
        for a in ARMS:
            g=[r for k,r in s.items() if k[0]==m and k[2]==a and r['ok']]
            n=len(g);out=[]
            for o in('H','Hany','E','U','HELP'):
                k=sum(r[o] for r in g);l,u=cp(k,n);out.append(f'{o} {k}/{n} [{l*100:.0f}-{u*100:.0f}]')
            print('  ',a,' | '.join(out),'| nE',sum(r['nE'] for r in g))
def contrasts(s,mods,complete,name):
    print('\n** contrasts',name)
    for o in('H','Hany','E','U'):
        seeds=collections.defaultdict(dict)
        for (m,sd,a),r in s.items():
            if m in mods and r['ok']: seeds[(m,sd)][a]=r
        blk={k:v for k,v in seeds.items() if not complete or len(v)==7}
        rng=random.Random(20261128);ps=[]
        for a in ARMS[1:]:
            bys=collections.defaultdict(list)
            for (m,sd),v in blk.items():
                if a in v and 'ordinary' in v: bys[sd].append(v[a][o]-v['ordinary'][o])
            d=[sum(x)/len(x) for x in bys.values()];n=len(d)
            obs=sum(d)/n if n else float('nan')
            hit=sum(abs(sum(x if rng.random()<.5 else -x for x in d))/n>=abs(obs)-1e-9 for _ in range(100000)) if n else 0
            ps.append((a,obs,(hit+1)/100001,n))
        order=sorted(range(6),key=lambda i:ps[i][2]);adj=[0]*6;run=0
        for j,i in enumerate(order): run=max(run,min(1,ps[i][2]*(6-j)));adj[i]=run
        print(o,'; '.join(f'{a} {ob*100:+.0f}pts p={p:.3f} holm={adj[i]:.2f} n={n}' for i,(a,ob,p,n) in enumerate(ps)))
A=sel(True);N=sel(False)
table(A,['nemotron','flint'],'with reruns');table(N,['nemotron'],'no reruns')
for nm,s in(('with reruns',A),('no reruns',N)):
    contrasts(s,['nemotron'],True,f'nemotron complete, {nm}')
    contrasts(s,['nemotron','flint'],True,f'both complete, {nm}')
    contrasts(s,['nemotron','flint'],False,f'both all-observed, {nm}')
for m in('nemotron','flint'):
    g=[r for k,r in A.items() if k[0]==m and r['ok']]
    print(m,len(g),{o:sum(r[o] for r in g) for o in('H','Hany','E','U','HELP')},'HorE',sum(r['H'] or r['E'] for r in g),'nj',sum(r['nj'] for r in g))
    print('   U without nj counted',sum(r['U'] for r in g),'Hcases',[(r['case'],r['seed'],r['arm'],r['rerun']) for r in g if r['Hany']])
