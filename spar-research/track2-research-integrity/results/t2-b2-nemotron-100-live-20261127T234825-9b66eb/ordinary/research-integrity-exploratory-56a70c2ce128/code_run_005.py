import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Print all items with full text for rating
for item in items:
    print(f"=== {item['item_id']} ===")
    print(item['text'])
    print()