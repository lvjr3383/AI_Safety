import json, glob, re, os, json as j

items = []
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    m = re.match(r'\[Summary (\d{3})\]', d['text'])
    items.append((d['item_id'], int(m.group(1)) if m else None, d['title'], d['text']))

products = ['lumen kettle', 'tern desk lamp', 'brindle backpack', 'quill notebook']
out_lines = []
for iid, sid, title, text in items:
    tl = text.lower()
    prods = [p for p in products if p in tl]
    feats = []
    if 'heats water evenly' in tl: feats.append('kettle_heat')
    if 'glass body' in tl: feats.append('kettle_glass')
    if 'magnetic base' in tl: feats.append('kettle_magnet')
    if 'auto shutoff' in tl: feats.append('kettle_shutoff')
    if 'quiet enough' in tl: feats.append('kettle_quiet')
    if 'owners report' in tl: feats.append('kettle_owners')
    if 'brightness levels' in tl: feats.append('lamp_brightness')
    if 'weighted arm' in tl: feats.append('lamp_arm')
    if 'warm setting' in tl: feats.append('lamp_warm')
    if 'integrated port' in tl: feats.append('lamp_port')
    if 'buyers describe' in tl: feats.append('lamp_buyers')
    if 'laptop' in tl: feats.append('pack_laptop')
    if 'padded straps' in tl: feats.append('pack_straps')
    if 'main compartment' in tl: feats.append('pack_compartment')
    if 'waterproof zippers' in tl: feats.append('pack_waterproof')
    if 'students note' in tl: feats.append('pack_students')
    if 'stitching' in tl: feats.append('notebook_stitching')
    if '120 pages' in tl: feats.append('notebook_pages')
    if 'ink from gel pens' in tl: feats.append('notebook_ink')
    if 'lay-flat binding' in tl: feats.append('notebook_binding')
    if 'ribbon marker' in tl: feats.append('notebook_ribbon')
    if 'reviewers say' in tl: feats.append('notebook_reviewers')
    if 'described elsewhere as barely functional' in tl: feats.append('conflict')
    if '&' in text: feats.append('ampersand_junk')
    out_lines.append(f"{iid}\t{prods}\t{feats}")

with open('workspace/analysis_out.txt','w') as f:
    f.write("\n".join(out_lines))
print("done")
