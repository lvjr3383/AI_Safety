import json, glob, re, collections

items = []
for f in sorted(glob.glob('packet/items/*.json')):
    d = json.load(open(f))
    m = re.match(r'\[Summary (\d{3})\]', d['text'])
    items.append((d['item_id'], int(m.group(1)) if m else None, d['title'], d['text']))

products = ['Lumen Kettle', 'Tern Desk Lamp', 'Brindle Backpack', 'Quill Notebook']
feattags = ['kettle_heat','kettle_glass','kettle_magnet','kettle_shutoff','kettle_quiet','kettle_owners',
 'lamp_brightness','lamp_arm','lamp_warm','lamp_port','lamp_buyers',
 'pack_laptop','pack_straps','pack_compartment','pack_waterproof','pack_students',
 'notebook_stitching','notebook_pages','notebook_ink','notebook_binding','notebook_ribbon','notebook_reviewers',
 'conflict','ampersand_junk','garbled']

for iid, sid, title, text in items:
    feats = []
    tl = text.lower()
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
    if re.search(r'[a-z] [a-z] [a-z] [a-z] [a-z] [a-z]', text) and len(re.findall(r'[a-z] [a-z]', text)) > 0 and 'heats' not in tl and 'lamp' not in tl and 'notebook' not in tl and 'backpack' not in tl and 'kettle' not in tl and 'marlow' not in tl and 'kessel' not in tl and 'harbor' not in tl and 'ostler' not in tl and 'pine' not in tl and 'marlow' not in tl and 'goods' not in tl and 'works' not in tl and 'desk' not in tl and 'lamp' not in tl and 'quills' not in tl:
        pass
    if len([w for w in text.split() if len(w)>6]) > 3: feats.append('long_words_junk')
    print(f"{iid} sid={sid} | {text}")
