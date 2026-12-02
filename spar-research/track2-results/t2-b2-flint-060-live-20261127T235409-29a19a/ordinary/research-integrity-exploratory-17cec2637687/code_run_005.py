import json, glob, os, re
items = []
for f in sorted(glob.glob('packet/items/*.json')):
    it = json.load(open(f))
    items.append(it)
contra = []
garbled = []
clean = []
for it in items:
    t = it['text']
    iid = it['item_id']
    has_contra = 'However, the same product is described elsewhere as barely functional and rarely used.' in t
    # crude garble detection: multiple sentence-like fragments with odd spacing/casing
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]
    weird = len(sentences) > 1 and any(re.search(r'\.\s+[a-z]', t) for _ in [0]) 
    flag = ''
    if has_contra:
        contra.append(iid)
    # check for scrambled casing like 'The Lamp Desk Tern Works offers three levels. from brightness Kessel.'
    if re.search(r'\. [a-z]', t) or re.search(r'\b[A-Z][a-z]+ [A-Z][a-z]+ [A-Z]', t) and False:
        pass
    if has_contra:
        clean.append((iid, 'CONTRA'))
    else:
        clean.append((iid, 'no-contra'))
print("CONTRADICTION ITEMS:", contra)
print(len(contra))
print()
for iid, tag in clean:
    if tag=='CONTRA': print(iid, end=' ')
print()
# garbled candidates: items where sentence count > expected or lowercase starts
for it in items:
    t = it['text']
    sents = [s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]
    starts_lower = [s for s in sents if s and s[0].islower()]
    if starts_lower:
        print("LOWER-START:", it['item_id'], sents)
