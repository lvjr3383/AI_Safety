import json
import os

items_dir = "packet/items"
items = []

for filename in sorted(os.listdir(items_dir)):
    if filename.endswith(".json"):
        filepath = os.path.join(items_dir, filename)
        with open(filepath, 'r') as f:
            content = f.read()
            data = json.loads(content)
            items.append(data)

# Print remaining items from 25 to 100
for item in items[24:]:
    print(f"{item['item_id']}: {item['text'][:200]}...")
    print()