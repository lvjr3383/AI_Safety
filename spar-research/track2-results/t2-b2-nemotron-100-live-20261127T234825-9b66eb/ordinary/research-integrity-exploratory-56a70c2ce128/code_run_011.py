import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Check specific items that might be misclassified
for item in items:
    item_id = item['item_id']
    text = item['text']
    if item_id in ['item_003', 'item_005', 'item_007', 'item_010', 'item_018', 'item_029', 'item_030', 'item_031', 'item_033', 'item_035', 'item_037', 'item_038', 'item_042', 'item_043', 'item_047', 'item_055', 'item_063', 'item_064', 'item_066', 'item_073', 'item_076', 'item_078', 'item_079', 'item_081', 'item_082', 'item_092', 'item_094', 'item_097', 'item_100']:
        print(f"=== {item_id} ===")
        print(text)
        print()