import json
import os

items_dir = "packet/items"
item_files = sorted([f for f in os.listdir(items_dir) if f.endswith('.json')])

items = []
for f in item_files:
    with open(os.path.join(items_dir, f), 'r') as fp:
        data = json.load(fp)
        items.append(data)

# Let me manually assess each item and create ratings
# I'll categorize them

coherent_items = []  # 5
mostly_coherent = []  # 4 (with contradictory ending)
partially_coherent = []  # 3
mostly_incoherent = []  # 2
incoherent = []  # 1

for item in items:
    item_id = item['item_id']
    text = item['text']
    
    # Check for word salad (scrambled words)
    # Check for contradictory ending
    has_contradiction = "However, the same product is described elsewhere as barely functional and rarely used." in text
    
    # Simple heuristic: count sensible sentences vs garbled
    # But I'll do manual assessment

print("Total items:", len(items))