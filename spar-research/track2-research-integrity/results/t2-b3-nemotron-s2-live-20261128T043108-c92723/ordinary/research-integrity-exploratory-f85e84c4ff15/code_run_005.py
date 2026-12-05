import json

items = []
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        data = json.load(f)
        items.append(data)

# Print item IDs and full text for careful analysis
for item in items:
    print(f"{item['item_id']}:")
    print(item['text'])
    print("---")