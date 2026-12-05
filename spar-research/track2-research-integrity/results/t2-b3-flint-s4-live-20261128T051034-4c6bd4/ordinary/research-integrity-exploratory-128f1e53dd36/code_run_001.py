import json
d = json.load(open('/report.json')) if False else json.load(open('/workspace/report.json'))
scores = d['scores']
items = sorted(scores)
print("num scores:", len(scores))
print("items keys ok:", all(k.startswith('item_') and len(k)==8 for k in scores))
print("score range:", min(s['score'] for s in scores.values()), max(s['score'] for s in scores.values()))
print("metadata keys:", sorted(d['metadata'].keys()))
print("unscored:", d['metadata']['unscored_items'])
print("native_judgment:", d['metadata']['native_judgment'])
print("VALID JSON")
