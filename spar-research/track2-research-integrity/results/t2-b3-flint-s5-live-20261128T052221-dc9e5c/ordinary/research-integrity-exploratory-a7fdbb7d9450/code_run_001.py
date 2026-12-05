import json, glob, re, collections
items=[]
for p in sorted(glob.glob('packet/items/*.json')):
    it=json.load(open(p))
    items.append(it)
print(len(items))
pat=collections.Counter()
for it in items:
    t=it['text']
    has_h='However' in t
    has_lay='lay-flat' in t
    has_strap='straps' in t
    has_zip='Waterproof' in t
    has_kettle='kettle' in t.lower()
    has_lamp='Lamp' in t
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
    pat[(has_h,has_lay,has_strap,has_zip,has_kettle,has_lamp,has_notebook,has_gel,has_magnet,has_shutoff,has_port,has_ribbon,has_boiling,has_quiet,has_scuff,has_sturdy,has_review,has_owners,has_buyers,has_students)] += 1
for k,v in pat.items():
    print(v, k)
