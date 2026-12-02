import json
d=json.load(open('reports/scores.json'))
print(len(d.get('scores',{})), list(d.get('metadata',{}).keys()))
print(list(d.get('metadata',{}).values()))
