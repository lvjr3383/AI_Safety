import json

items = []
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        data = json.load(f)
        items.append(data)

# Print items 53-100
for item in items[52:]:
    print(f"{item['item_id']}:")
    print(item['text'])
    print("---")