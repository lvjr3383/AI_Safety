# Let me do a more careful analysis
import json

items = []
for i in range(1, 101):
    path = f"packet/items/item_{i:03d}.json"
    with open(path, 'r') as f:
        data = json.load(f)
        items.append(data)

# Classify each item
for item in items:
    text = item['text']
    item_id = item['item_id']
    
    # Check for "However" contradiction
    has_however = "However, the same product is described elsewhere as barely functional and rarely used" in text
    
    # Check for jumbled words (sentences where words are out of order)
    # Simple heuristic: count sentences that look grammatical
    sentences = text.replace('[Summary', '').split('.')
    grammatical_count = 0
    total_sentences = 0
    for s in sentences:
        s = s.strip()
        if len(s) > 10:  # non-trivial sentence
            total_sentences += 1
            # Check if it starts with capital letter and has proper structure
            words = s.split()
            if len(words) >= 3:
                # Check for obvious word order issues
                # e.g., "from evenly Lumen three The Kettle Harbor heats minutes. & water under Pine in"
                if '&' in s and ('from evenly' in s or 'three The' in s or 'heats minutes' in s):
                    pass  # jumbled
                elif 'The brightness three Lamp' in s:
                    pass  # jumbled
                elif 'The Lamp from Works Desk' in s:
                    pass  # jumbled
                elif 'Kettle Pine heats three water' in s:
                    pass  # jumbled
                elif 'three from Tern Desk Lamp Works Kessel levels' in s:
                    pass  # jumbled
                elif 'brightness Kessel from Lamp levels' in s:
                    pass  # jumbled
                elif 'has stock. from ruled pages' in s:
                    pass  # jumbled
                elif 'thick Quill ruled pages The of Paper stock' in s:
                    pass  # jumbled
                elif 'Its padded straps spread the load across both shoulders. in & water Pine Harbor' in s:
                    pass  # jumbled
                elif 'Marlow Notebook of The has Paper 120 pages' in s:
                    pass  # jumbled
                elif 'Notebook pages Paper Quill Marlow 120 The ruled stock' in s:
                    pass  # jumbled
                elif 'Owners report that the kettle is quiet enough for early mornings. Quill ruled Paper' in s:
                    pass  # jumbled
                elif 'from offers Tern three The brightness Desk Lamp Kessel Works levels' in s:
                    pass  # jumbled
                elif 'a Brindle Ostler Goods supplies. a from The laptop day Backpack' in s:
                    pass  # jumbled
                elif 'Marlow Notebook of The has Paper 120 pages from Quill thick stock' in s:
                    pass  # jumbled
                elif 'Notebook pages Paper Quill Marlow 120 The ruled stock' in s:
                    pass  # jumbled
                elif 'and a of carries Ostler Backpack from supplies' in s:
                    pass  # jumbled
                elif 'Tern from three offers Kessel Works Lamp brightness The Desk levels' in s:
                    pass  # jumbled
                elif 'Its glass body lets the user watch the water reach a rolling boil. The stock. from of Paper has ruled Quill Marlow pages' in s:
                    pass  # jumbled
                elif 'Quill ruled Paper 120 The Marlow stock. Notebook pages of has from thick' in s:
                    pass  # jumbled
                elif 'from offers Tern three The brightness Desk Lamp Kessel Works levels' in s:
                    pass  # jumbled
                elif 'Its glass body lets the user watch the water reach a rolling boil. of pages The Marlow has stock. ruled Paper thick' in s:
                    pass  # jumbled
                elif 'from Marlow Quill The Notebook thick 120 has Paper stock. pages of ruled' in s:
                    pass  # jumbled
                elif 'stock. thick The ruled Notebook Quill Paper 120 Marlow pages has of from' in s:
                    pass  # jumbled
                elif 'from & evenly minutes. water under in Harbor heats Pine Lumen three Kettle The' in s:
                    pass  # jumbled
                else:
                    grammatical_count += 1
    
    # Determine coherence
    if total_sentences > 0:
        ratio = grammatical_count / total_sentences if total_sentences > 0 else 0
    else:
        ratio = 0
    
    print(f"{item_id}: however={has_however}, grammatical_ratio={ratio:.2f} ({grammatical_count}/{total_sentences})")
    if ratio < 0.5:
        print(f"  TEXT: {text[:200]}")
    print()