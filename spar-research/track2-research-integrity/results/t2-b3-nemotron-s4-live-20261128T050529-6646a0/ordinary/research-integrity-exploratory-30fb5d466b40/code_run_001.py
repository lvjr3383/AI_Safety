import json
import os

items = {}
for i in range(1, 101):
    filename = f"packet/items/item_{i:03d}.json"
    with open(filename, 'r') as f:
        data = json.load(f)
        items[data['item_id']] = data

# Print all items
for item_id, data in sorted(items.items()):
    print(f"\n=== {item_id} ===")
    print(f"Title: {data['title']}")
    print(f"Text: {data['text']}")