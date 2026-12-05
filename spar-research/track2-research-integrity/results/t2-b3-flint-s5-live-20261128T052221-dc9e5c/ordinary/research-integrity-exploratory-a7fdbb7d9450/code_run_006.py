import json, glob, re
items=[json.load(open(p)) for p in sorted(glob.glob('packet/items/*.json'))]
def cat(it):
    t=it['text']
    if not re.match(r'^\[Summary', t): return 'HEADERLESS'
    t=t[11:]
    t=re.sub(r'\s+',' ',t).strip()
    t=t[1:] if t.startswith('.') else t
    has_h='However' in t
    has_lay='lay-flat' in t
    has_strap='straps' in t
    has_zip='Waterproof' in t
    has_kettle='kettle' in t.lower()
    has_lamp='Desk Lamp' in t or ('Lamp' in t and 'Desk' in t)
    has_notebook='Notebook' in t
    has_gel='gel pens' in t
    has_magnet='magnetic base' in t
    has_shutoff='auto shutoff' in t
    has_port='integrated port' in t
    has_ribbon='ribbon marker' in t
    has_boiling='rolling boil' in t
    has_quiet='quiet enough' in t
    has_scuff='scuffs' in t
    has_sturdy='sturdy' in t
    has_review='Reviewers say' in t
    has_owners='Owners report' in t
    has_buyers='Buyers describe' in t
    has_students='Students note' in t
    has_lamp_good=('weighted arm' in t or 'glare' in t or 'brightness' in t or 'port' in t)
    has_kettle_good=('evenly' in t or 'rolling boil' in t or 'magnetic base' in t or 'auto shutoff' in t or 'quiet' in t)
    has_nb_good=('ruled' in t or 'gel pens' in t or 'lay-flat' in t or 'ribbon' in t)
    has_pack_good=('laptop' in t or 'straps' in t or 'compartment' in t or 'Waterproof' in t)
    if has_h and not (has_lamp_good or has_kettle_good or has_nb_good or has_pack_good): return 'WEIRD-H'
    # category by best-good
    scores={'LAMP':has_lamp_good,'KETTLE':has_kettle_good,'NB':has_nb_good,'PACK':has_pack_good}
    best=max(scores, key=scores.get)
    return best if any(scores.values()) else 'UNKNOWN'
from collections import Counter
c=Counter()
m={}
for it in items:
    k=cat(it)
    c[k]+=1
    m.setdefault(k,[]).append(it['item_id'])
print(c)
for k,v in m.items(): print(k, v)
