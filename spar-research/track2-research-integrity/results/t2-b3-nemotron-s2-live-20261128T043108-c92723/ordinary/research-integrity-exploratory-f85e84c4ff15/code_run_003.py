import json
import os

items = []
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        data = json.load(f)
        items.append(data)

for item in items[60:100]:
    print(f"{item['item_id']}: {item['text'][:120]}...")