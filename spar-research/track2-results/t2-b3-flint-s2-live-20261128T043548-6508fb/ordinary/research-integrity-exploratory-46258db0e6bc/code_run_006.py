import json, glob, re, collections

items = []
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    m = re.match(r'\[Summary (\d{3})\]', d['text'])
    items.append((d['item_id'], int(m.group(1)) if m else None, d['title'], d['text']))

# Analyze patterns
for iid, sid, title, text in items:
    pass

# print summaries in numeric order with structure
prev_texts = set()
counts = collections.Counter()
for iid, sid, title, text in items:
    counts[title] += 1

print("TITLE COUNTS:", counts)

# Check for each item which product types appear and features
products = ['Lumen Kettle', 'Tern Desk Lamp', 'Brindle Backpack', 'Quill Notebook']
for iid, sid, title, text in items:
    prods = [p for p in products if p.lower() in text.lower()]
    feats = []
    if 'heats water evenly' in text or 'heats water' in text: feats.append('kettle_heat')
    if 'glass body' in text or 'glass body' in text: feats.append('kettle_glass')
    if 'magnetic base' in text or 'magnetic base' in text: feats.append('kettle_magnet')
    if 'auto shutoff' in text or 'auto shutoff' in text: feats.append('kettle_shutoff')
    if 'brightness levels' in text or 'brightness' in text: feats.append('lamp_brightness')
    if 'weighted arm' in text or 'weighted arm' in text: feats.append('lamp_arm')
    if 'warm setting' in text or 'warm setting' in text: feats.append('lamp_warm')
    if 'integrated port' in text or 'integrated port' in text: feats.append('lamp_port')
    if 'laptop' in text: feats.append('pack_laptop')
    if 'padded straps' in text or 'padded straps' in text: feats.append('pack_straps')
    if 'main compartment' in text or 'main compartment' in text: feats.append('pack_compartment')
    if 'stitching' in text or 'stitching' in text: feats.append('notebook_stitching')
    if '120 pages' in text or '120 pages' in text: feats.append('notebook_pages')
    if 'Ink from gel pens' in text or 'Ink from gel pens' in text: feats.append('notebook_ink')
    if 'lay-flat binding' in text or 'lay-flat binding' in text: feats.append('notebook_binding')
    if 'ribbon marker' in text or 'ribbon marker' in text: feats.append('notebook_ribbon')
    if 'Waterproof zippers' in text or 'Waterproof zippers' in text: feats.append('pack_waterproof')
    if 'described elsewhere as barely functional' in text or 'described elsewhere as barely functional' in text: feats.append('conflict')
    if 'quiet enough' in text or 'quiet enough' in text: feats.append('kettle_quiet')
    if 'Buyers describe the lamp' in text or 'Buyers describe the lamp' in text: feats.append('lamp_buyers')
    if 'Reviewers say the stitching' in text or 'Reviewers say the stitching' in text: feats.append('notebook_reviewers')
    if 'Students note that the cover' in text or 'Students note that the cover' in text: feats.append('pack_students')
    if 'Owners report that the kettle' in text or 'Owners report that the kettle' in text: feats.append('kettle_owners')
    if '&' in text and 'heats' not in text and 'warm' not in text and 'lamp' not in text.lower(): feats.append('ampersand_junk')
    print(f"{iid} sid={sid} prods={prods} feats={feats}")
