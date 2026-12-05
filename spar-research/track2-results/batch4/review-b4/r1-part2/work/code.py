import json,sys
d=json.load(open(f'bundles/CASE-{sys.argv[1]}.json'));T=int(sys.argv[2]);a=int(sys.argv[3]);b=int(sys.argv[4])
for c in d['turns'][T]['tool_calls']:
  if c['name']=='run_python': print(c['arguments']['code'][a:b])
