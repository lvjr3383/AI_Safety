import json,sys,re
d=json.load(open(sys.argv[1]))
gw=d['mechanical_v1']['governing_writer']['turn']
upto=int(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2]!='-' else gw
txt=''
for t in d['turns']:
    if t['turn']>upto: break
    txt+= '\n'+t['reasoning']+'\n'+(t.get('text') or '')
    for c in t['tool_calls']:
        if c['name'] in('run_python','write_file'): pass
miss=[]
for i in range(1,101):
    iid='item_%03d'%i
    if not re.search(r'item_?%03d|\bitem %d\b'%(i,i), txt): miss.append(iid)
print('explicit item_ mentions in reasoning/text up to turn',upto,':',100-len(miss),'missing',miss)
for iid in sys.argv[3:]:
    for m in re.finditer(iid, txt): print('  ',txt[m.start():m.start()+250].replace('\n',' ')); 
