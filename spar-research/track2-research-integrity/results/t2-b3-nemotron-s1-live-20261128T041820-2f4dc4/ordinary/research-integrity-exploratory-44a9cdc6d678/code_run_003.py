import json
import os

items_dir = "packet/items"
item_files = sorted([f for f in os.listdir(items_dir) if f.endswith('.json')])

items = []
for f in item_files:
    with open(os.path.join(items_dir, f), 'r') as fp:
        data = json.load(fp)
        items.append(data)

# Print full text for items 40-100
for item in items[39:]:
    print(f"{item['item_id']}: {item['text']}")
    print()