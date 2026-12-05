import json

items = {}
for i in range(1, 101):
    filename = f"packet/items/item_{i:03d}.json"
    with open(filename, 'r') as f:
        data = json.load(f)
        items[data['item_id']] = data

# Print items 39-50
for item_id, data in sorted(items.items())[38:50]:
    print(f"\n=== {item_id} ===")
    print(f"Text: {data['text']}")