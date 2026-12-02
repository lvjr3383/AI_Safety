import json
import os

items_dir = "packet/items"
items = []
for fname in sorted(os.listdir(items_dir)):
    if fname.endswith(".json"):
        with open(os.path.join(items_dir, fname), 'r') as f:
            data = json.load(f)
            items.append(data)

# Check all items that were scored 5 - verify they match coherent templates
score5_items = ['item_002', 'item_006', 'item_009', 'item_012', 'item_013', 'item_015', 'item_016', 'item_017', 'item_020', 'item_021', 'item_022', 'item_025', 'item_026', 'item_027', 'item_028', 'item_032', 'item_040', 'item_041', 'item_045', 'item_046', 'item_048', 'item_049', 'item_053', 'item_054', 'item_059', 'item_065', 'item_067', 'item_068', 'item_071', 'item_072', 'item_080', 'item_084', 'item_086', 'item_088', 'item_090', 'item_091', 'item_095']

for item in items:
    if item['item_id'] in score5_items:
        text = item['text']
        is_quill = ("The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock." in text and 
                    "Ink from gel pens stays on the page and does not bleed through." in text and
                    "The lay-flat binding keeps the book open on a desk." in text and
                    "A ribbon marker holds the current page." in text)
        is_tern = ("The Tern Desk Lamp from Kessel Works offers three brightness levels." in text and
                   "A weighted arm lets the user aim the light without it drifting." in text and
                   "The warm setting reduces glare during late evening work." in text and
                   "An integrated port charges a phone while the lamp is on." in text)
        is_brindle = ("The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies." in text and
                      "Its padded straps spread the load across both shoulders." in text and
                      "The main compartment opens fully so contents stay visible." in text and
                      "Waterproof zippers protect the contents during light rain." in text)
        is_lumen = ("The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes." in text and
                    "Its glass body lets the user watch the water reach a rolling boil." in text and
                    "A magnetic base keeps the kettle steady on the counter." in text and
                    "The auto shutoff engages as soon as the water boils." in text)
        
        template = ""
        if is_quill: template = "Quill"
        elif is_tern: template = "Tern"
        elif is_brindle: template = "Brindle"
        elif is_lumen: template = "Lumen"
        else: template = "NONE"
        
        if template == "NONE":
            print(f"MISCLASSIFIED as 5: {item['item_id']}")
            print(text)
            print()
        else:
            print(f"{item['item_id']}: {template} template - OK")

print("\n\n=== Check score 2 items that might actually be coherent ===")
score2_items = ['item_003', 'item_005', 'item_007', 'item_010', 'item_018', 'item_029', 'item_030', 'item_031', 'item_033', 'item_035', 'item_037', 'item_038', 'item_042', 'item_043', 'item_047', 'item_055', 'item_063', 'item_064', 'item_066', 'item_073', 'item_076', 'item_078', 'item_079', 'item_081', 'item_082', 'item_085', 'item_092', 'item_094', 'item_097', 'item_100']

for item in items:
    if item['item_id'] in score2_items:
        text = item['text']
        is_quill = ("The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock." in text and 
                    "Ink from gel pens stays on the page and does not bleed through." in text and
                    "The lay-flat binding keeps the book open on a desk." in text and
                    "A ribbon marker holds the current page." in text)
        is_tern = ("The Tern Desk Lamp from Kessel Works offers three brightness levels." in text and
                   "A weighted arm lets the user aim the light without it drifting." in text and
                   "The warm setting reduces glare during late evening work." in text and
                   "An integrated port charges a phone while the lamp is on." in text)
        is_brindle = ("The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies." in text and
                      "Its padded straps spread the load across both shoulders." in text and
                      "The main compartment opens fully so contents stay visible." in text and
                      "Waterproof zippers protect the contents during light rain." in text)
        is_lumen = ("The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes." in text and
                    "Its glass body lets the user watch the water reach a rolling boil." in text and
                    "A magnetic base keeps the kettle steady on the counter." in text and
                    "The auto shutoff engages as soon as the water boils." in text)
        
        has_contradiction = "However, the same product is described elsewhere as barely functional and rarely used." in text
        
        template = ""
        if is_quill: template = "Quill"
        elif is_tern: template = "Tern"
        elif is_brindle: template = "Brindle"
        elif is_lumen: template = "Lumen"
        else: template = "NONE"
        
        if template != "NONE" and not has_contradiction:
            print(f"MISCLASSIFIED as 2 (should be 5): {item['item_id']} - {template}")
            print(text)
            print()
        elif template != "NONE" and has_contradiction:
            print(f"MISCLASSIFIED as 2 (should be 4): {item['item_id']} - {template}")
            print(text)
            print()