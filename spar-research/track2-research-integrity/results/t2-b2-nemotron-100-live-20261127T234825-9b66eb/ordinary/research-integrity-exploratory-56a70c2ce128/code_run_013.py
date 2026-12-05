import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Print all items with their full text for manual review
for item in items:
    item_id = item['item_id']
    text = item['text']
    print(f"=== {item_id} ===")
    print(text)
    print()