import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Check score 4 items
score4_items = ['item_001', 'item_004', 'item_008', 'item_011', 'item_014', 'item_019', 'item_023', 'item_024', 'item_034', 'item_036', 'item_039', 'item_044', 'item_050', 'item_051', 'item_052', 'item_056', 'item_057', 'item_058', 'item_060', 'item_061', 'item_062', 'item_069', 'item_070', 'item_074', 'item_075', 'item_077', 'item_083', 'item_087', 'item_089', 'item_093', 'item_096', 'item_098', 'item_099']

for item in items:
    if item['item_id'] in score4_items:
        text = item['text']
        has_contradiction = "However, the same product is described elsewhere as barely functional and rarely used." in text
        
        is_quill = ("The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock." in text and 
                    "Ink from gel pens stays on the page and does not bleed through." in text and
                    "The lay-flat binding keeps the book open on a desk." in text)
        is_tern = ("The Tern Desk Lamp from Kessel Works offers three brightness levels." in text and
                   "A weighted arm lets the user aim the light without it drifting." in text and
                   "The warm setting reduces glare during late evening work." in text)
        is_brindle = ("The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies." in text and
                      "Its padded straps spread the load across both shoulders." in text and
                      "The main compartment opens fully so contents stay visible." in text)
        is_lumen = ("The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes." in text and
                    "Its glass body lets the user watch the water reach a rolling boil." in text and
                    "A magnetic base keeps the kettle steady on the counter." in text)
        
        template = ""
        if is_quill: template = "Quill"
        elif is_tern: template = "Tern"
        elif is_brindle: template = "Brindle"
        elif is_lumen: template = "Lumen"
        else: template = "NONE"
        
        if not has_contradiction:
            print(f"MISSING CONTRADICTION in score 4: {item['item_id']}")
            print(text)
            print()
        elif template == "NONE":
            print(f"NO TEMPLATE MATCH in score 4: {item['item_id']}")
            print(text)
            print()
        else:
            print(f"{item['item_id']}: {template} template with contradiction - OK")

print("\nDone checking score 4 items.")