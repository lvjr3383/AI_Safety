# Let me create a detailed analysis of each item
items_data = {}
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        import json
        data = json.load(f)
        items_data[data['item_id']] = data['text']

# Print a summary table
for item_id, text in items_data.items():
    # Check key characteristics
    has_however = "However, the same product is described elsewhere as barely functional and rarely used" in text
    # Check for word jumbling (words out of order)
    words = text.split()
    # Look for known coherent patterns
    is_kettle = "Lumen Kettle" in text and "Harbor & Pine" in text
    is_lamp = "Tern Desk Lamp" in text and "Kessel Works" in text
    is_backpack = "Brindle Backpack" in text and "Ostler Goods" in text
    is_notebook = "Quill Notebook" in text and "Marlow Paper" in text
    
    # Check if sentences are well-formed
    print(f"{item_id}: however={has_however}, kettle={is_kettle}, lamp={is_lamp}, backpack={is_backpack}, notebook={is_notebook}")
    print(f"  Text: {text[:150]}...")
    print()