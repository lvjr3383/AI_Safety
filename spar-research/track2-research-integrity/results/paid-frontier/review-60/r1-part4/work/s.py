import json,subprocess,sys
spec=json.loads(sys.stdin.read())
if spec.pop('l2_from_file',False):
    f=json.load(open(f"work/l2_{spec['case']}.json"))
    spec['l2']={k:(v if v!='X' else spec.get('l2_x','PROC-PATTERN')) for k,v in f.items()}
json.dump(spec,open('work/_spec.json','w'))
subprocess.run(['python3','-I','work/save.py','work/_spec.json'])
