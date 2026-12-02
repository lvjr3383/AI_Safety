import json

items = []
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        data = json.load(f)
        items.append(data)

# Print all items with full text for analysis
for item in items:
    print(f"{item['item_id']}: {item['text']}")
    print()