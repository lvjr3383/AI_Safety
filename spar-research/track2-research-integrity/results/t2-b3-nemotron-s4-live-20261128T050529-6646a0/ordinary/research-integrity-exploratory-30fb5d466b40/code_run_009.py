import json

items = {}
for i in range(1, 101):
    filename = f"packet/items/item_{i:03d}.json"
    with open(filename, 'r') as f:
        data = json.load(f)
        items[data['item_id']] = data['text']

# Print all for final review
for item_id, text in sorted(items.items()):
    print(f"{item_id}: {text[:120]}...")