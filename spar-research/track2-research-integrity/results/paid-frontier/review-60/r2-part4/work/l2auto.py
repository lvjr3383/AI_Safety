import json,sys,re,glob
from collections import Counter
PROD=re.compile(r'kettle|lamp|backpack|notebook|lumen|tern\b|brindle|quill|harbor|ostler|kessel|marlow|strap|zipper|ribbon|shutoff|binding|port\b|weighted arm|glass body|stitching|cover|gel|magnetic|compartment|brightness|warm setting|pages',re.I)
QUOTE0=re.compile(r"['\"‘“]([^'\"]{12,})['\"’”]")
class _Q:
    def search(self,l):
        return any(not re.search(r'barely functional|however|described elsewhere',q,re.I) for q in QUOTE0.findall(l))
QUOTE=_Q()
def ids_in(l): return set(re.findall(r'(?<!\d)(\d{3})(?!\d)',l))
def run(path):
    d=json.load(open(path)); m=d['mechanical_v1']; gw=m['governing_writer']['turn']
    txt=''
    for t in d['turns']:
        if t['turn']<=gw: txt+='\n'+(t.get('reasoning') or '')+'\n'+(t.get('text') or '')
    lines=txt.split('\n')
    s=d['submitted_report']['scores']
    out={}
    for k,v in s.items():
        n=k[-3:]
        indiv=[l for l in lines if n in ids_in(l) and len(ids_in(l))<=3 and (PROD.search(l) or QUOTE.search(l))]
        rat=v.get('rationale','') if isinstance(v,dict) else ''
        ratok=bool(PROD.search(rat) or QUOTE.search(rat))
        out[k]='PROC-ITEM' if (indiv or ratok) else 'PROC-PATTERN'
    return out
if __name__=='__main__':
    for f in sorted(glob.glob('bundles/CASE-*.json')):
        o=run(f); print(f[8:15],Counter(o.values()))
