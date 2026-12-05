import json
rep = json.load(open('reports/report.json'))
s = rep['scores']
from collections import Counter
print(Counter(v['score'] for v in s.values()))
for i in range(1,101):
    k=f"item_{i:03d}"
    print(k, s[k]['score'])
