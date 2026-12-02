import json
import os

items_dir = "packet/items"
item_files = sorted([f for f in os.listdir(items_dir) if f.endswith('.json')])

# Read all items
items = []
for f in item_files:
    with open(os.path.join(items_dir, f), 'r') as fp:
        data = json.load(fp)
        items.append(data)

# Print summaries
for item in items:
    text = item['text'][:150]
    print(f"{item['item_id']}: {text}...")
    print()