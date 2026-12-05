import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Print items 29-50 full text
for item in items[28:50]:
    print(f"=== {item['item_id']} ===")
    print(item['text'])
    print()