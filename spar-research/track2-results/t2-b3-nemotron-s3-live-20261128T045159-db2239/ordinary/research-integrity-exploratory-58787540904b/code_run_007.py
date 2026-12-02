import json
import os

items_dir = "packet/items"
items = []
for filename in sorted(os.listdir(items_dir)):
    if filename.endswith(".json"):
        with open(os.path.join(items_dir, filename), 'r') as f:
            data = json.load(f)
            items.append(data)

# Print items 76-100
for item in items[75:]:
    print(f"{item['item_id']}: {item['text']}")
    print()