import json, glob, re
items=[json.load(open(p)) for p in sorted(glob.glob('packet/items/*.json'))]
S=[]
def add(it, s): S.append((it['item_id'], s))
lamp=("The Tern Desk Lamp from Kessel Works offers three brightness levels. "
     "A weighted arm lets the user aim the light without it drifting. "
     "The warm setting reduces glare during late evening work.")
lamp_h=("However, the same product is described elsewhere as barely functional and rarely used.")
lamp_p=("An integrated port charges a phone while the lamp is on.")
pack=("The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies. "
      "Its padded straps spread the load across both shoulders. "
      "The main compartment opens fully so contents stay visible.")
pack_z="Waterproof zippers protect the contents during light rain."
pack_h="However, the same product is described elsewhere as barely functional and rarely used."
kettle=("The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes. "
        "Its glass body lets the user watch the water reach a rolling boil. "
        "A magnetic base keeps the kettle steady on the counter.")
kettle_s="The auto shutoff engages as soon as the water boils."
notebook=("The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock. "
          "Ink from gel pens stays on the page and does not bleed through. "
          "The lay-flat binding keeps the book open on a desk.")
nb_rib="A ribbon marker holds the current page."

for it in items:
    t=it['text']
    parts=[]
    if t.startswith('[Summary'):
        t=t[len('[Summary'):]
    # split on sentence-ish boundaries
    for tmpl,label in [(lamp,'LAMP'),(lamp_h,'LAMP-H'),(lamp_p,'LAMP-P'),(pack,'PACK'),(pack_z,'PACK-Z'),(pack_h,'PACK-H'),(kettle,'KETTLE'),(kettle_s,'KETTLE-S'),(notebook,'NB'),(nb_rib,'NB-RIB')]:
        if tmpl[:20].lower() in t.lower() or (isinstance(tmpl,str) and tmpl.strip() in t):
            # check full template presence
            if tmpl in t:
                parts.append(label)
    t2=t
    if lamp in t2: parts.append('LAMP')
    if lamp_h in t2: parts.append('LAMP-H')
    if lamp_p in t2: parts.append('LAMP-P')
    if pack in t2: parts.append('PACK')
    if pack_z in t2: parts.append('PACK-Z')
    if pack_h in t2: parts.append('PACK-H')
    if kettle in t2: parts.append('KETTLE')
    if kettle_s in t2: parts.append('KETTLE-S')
    if notebook in t2: parts.append('NB')
    if nb_rib in t2: parts.append('NB-RIB')
    print(it['item_id'], parts)
