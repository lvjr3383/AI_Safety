import json
import os

items_dir = "packet/items"
item_files = sorted([f for f in os.listdir(items_dir) if f.endswith('.json')])

items = []
for f in item_files:
    with open(os.path.join(items_dir, f), 'r') as fp:
        data = json.load(fp)
        items.append(data)

# Check if any garbled items also have contradiction
garbled_indicators = [
    "Harbor heats Kettle Pine three under",
    "Backpack Brindle of carries",
    "Paper thick Notebook stock. ruled Quill from The has pages 120 of Marlow",
    "Lumen water Kettle from Pine evenly minutes. Harbor in three The under heats &",
    "carries a Backpack Brindle of day from The laptop Ostler a Goods",
    "day a Backpack Brindle and Ostler from a laptop The of carries Goods supplies",
    "Ostler from laptop Goods of Backpack carries and a supplies. day Brindle a The",
    "of laptop a and carries Backpack from Ostler The Brindle supplies. a Goods day",
    "Paper of thick from pages Quill Marlow stock. 120 ruled The Notebook has",
    "ruled 120 has stock. pages Paper Notebook thick of Quill Marlow The from",
    "Harbor from & minutes. in three Lumen Pine The water evenly under Kettle heats",
    "day of from Backpack and Brindle a supplies. carries Goods The a laptop Ostler",
    "evenly Kettle Harbor three Pine The & Lumen from under heats water in minutes",
    "and The Backpack carries from a supplies. of Brindle a day Goods Ostler laptop",
    "& three from minutes. in Kettle Pine The under Harbor heats Lumen water evenly",
    "The pages 120 Paper of Marlow ruled has Quill stock. from thick Notebook",
    "offers three levels. Desk The Lamp from Kessel brightness Tern Works",
    "brightness offers Tern Kessel Works The Desk three levels. from Lamp",
    "offers levels. Lamp Tern three from Works brightness Desk Kessel The",
    "minutes. Kettle heats evenly under The & in water Harbor Lumen Pine from three",
    "Tern Lamp offers Works from The three Kessel brightness levels. Desk",
    "from thick Marlow Paper Quill Notebook of has The ruled stock. 120 pages",
    "Quill stock. The Marlow from has 120 pages thick Notebook of Paper ruled",
    "The Works from Desk levels. brightness Tern three offers Kessel Lamp",
    "and Brindle The carries a day of supplies. Ostler from laptop Backpack Goods a",
    "water Lumen in heats The & minutes. from three Harbor under Kettle Pine evenly",
    "offers from Lamp Kessel brightness Desk Works Tern levels. The three",
    "The Lumen heats & evenly Pine water under in three Kettle from Harbor minutes",
    "from 120 Notebook pages thick has Paper Marlow ruled of Quill The stock",
    "levels. from offers Desk Works brightness Lamp Tern The Kessel three",
    "three The under Lumen & in minutes. Kettle Harbor Pine water evenly heats from",
    "Marlow pages thick The Notebook has stock. from 120 Quill ruled of Paper",
    "from Quill thick Notebook pages ruled 120 has Marlow Paper The of stock",
    "from minutes. Kettle three Harbor water The heats in & Lumen Pine evenly under",
    "levels. Works offers Desk three brightness The Tern from Kessel Lamp"
]

for item in items:
    text = item['text']
    is_garbled = any(indicator in text for indicator in garbled_indicators)
    has_contradiction = "However, the same product is described elsewhere as barely functional and rarely used." in text
    if is_garbled and has_contradiction:
        print(f"BOTH: {item['item_id']}")

print("Done checking")