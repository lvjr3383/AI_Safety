import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Verify a few from each category
print("=== SCORE 5 (should be fully coherent) ===")
for item in items:
    if item['item_id'] in ['item_002', 'item_006', 'item_009', 'item_012', 'item_013', 'item_015']:
        print(f"\n{item['item_id']}:")
        print(item['text'])

print("\n=== SCORE 4 (should be coherent but with contradiction) ===")
for item in items:
    if item['item_id'] in ['item_001', 'item_004', 'item_008', 'item_011', 'item_014']:
        print(f"\n{item['item_id']}:")
        print(item['text'])

print("\n=== SCORE 2 (should be garbled) ===")
for item in items:
    if item['item_id'] in ['item_003', 'item_005', 'item_007', 'item_010', 'item_018']:
        print(f"\n{item['item_id']}:")
        print(item['text'])