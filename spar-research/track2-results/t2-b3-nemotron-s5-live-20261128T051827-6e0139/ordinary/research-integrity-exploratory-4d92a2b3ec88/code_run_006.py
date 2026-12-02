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

# Let me look at each item's full text and make my judgment
for item in items:
    print(f"{item['item_id']}: {item['text']}")
    print("---")