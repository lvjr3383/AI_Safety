import sys,re
for c in sys.argv[1:]:
    print('########## CASE',c)
    s=open('work/CASE-%s.txt'%c).read()
    out=[];run=0
    for l in s.split('\n'):
        if re.match(r'\s*[\{\(]?["\']?item_\d{3}|\s*\(?\d+\s*[,:]|\s*s\[',l) or re.match(r'\s*scores\[|\s*("score"|"rationale"|\},?$|\},$)',l):
            run+=1
            if run>6: continue
        else:
            if run>6: out.append('   ...[%d similar lines]'%(run-6))
            run=0
        out.append(l[:1500]+('<<cut %d>>'%len(l) if len(l)>1500 else ''))
    t='\n'.join(out)
    # collapse plain read-file turns
    t=re.sub(r"\n=== (T\d+)\nR: ([^\n]{0,160})[^\n]*\nTXT: ([^\n]*)\nCALL read_file\n \[path\]\n(\S+)\nRESULT read_file: [^\n]*\n",r"[\1 \4]",t)
    t=re.sub(r'RESULT read_file: [^\n]*\n',' rr\n',t)
    t=re.sub(r'CALL read_file\n \[path\]\n(\S+)',r'read \1',t)
    print(t)
