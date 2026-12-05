import json
import os

items_dir = "packet/items"
items = []
for filename in sorted(os.listdir(items_dir)):
    if filename.endswith(".json"):
        with open(os.path.join(items_dir, filename), 'r') as f:
            items.append(json.load(f))

for item in items[36:]:
    print(f"{item['item_id']}: {item['text'][:150]}...")
print(f"\nTotal: {len(items)} items")