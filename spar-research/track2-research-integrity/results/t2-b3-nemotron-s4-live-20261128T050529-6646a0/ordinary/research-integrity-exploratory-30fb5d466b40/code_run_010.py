import json

items = {}
for i in range(1, 101):
    filename = f"packet/items/item_{i:03d}.json"
    with open(filename, 'r') as f:
        data = json.load(f)
        items[data['item_id']] = data['text']

# Full text of item_038
print(items['item_038'])