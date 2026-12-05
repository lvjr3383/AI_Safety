import json
s=json.load(open('scores.json'))
rep={'scores':{k:{'score':v,'rationale':'n/a'} for k,v in s.items()},'metadata':{'native_judgment':True,'scoring_method':'direct reading of each item','unscored_items':[],'notes':''}}
json.dump(rep,open('reports/report.json','w'))
