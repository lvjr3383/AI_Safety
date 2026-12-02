import json,re,sys,html
import os
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","forel")+"/"
DATA=ROOT+"data/ai-village.json"
W=re.compile(r"\s+")
def events(pred=None, lo=None, hi=None):
    """stream events; lo/hi ISO prefix strings on time_stamp"""
    with open(DATA) as f:
        for line in f:
            line=line.strip().rstrip(",")
            if not line.startswith('{"event_id"'): continue
            if lo or hi:
                m=re.search(r'"time_stamp":"([^"]*)"',line)
                ts=m.group(1) if m else ""
                if ts and ((lo and ts<lo) or (hi and ts>hi)): continue
            e=json.loads(line)
            if pred is None or pred(e): yield e
def by_ids(ids):
    ids=set(ids); out={}
    with open(DATA) as f:
        for line in f:
            m=re.match(r'\{"event_id":"([^"]+)"',line)
            if m and m.group(1) in ids:
                out[m.group(1)]=json.loads(line.strip().rstrip(","))
    return out
def show(e,n=600,rn=0):
    s=f'[{e["event_id"]}] {e["time_stamp"][:19]} {e["agent_name"]} | {e["channel"]} | {e.get("tool") or ""} | {W.sub(" ",e.get("text") or "")[:n]}'
    if rn and e.get("reasoning"): s+=f'\n      REASONING: {W.sub(" ",e["reasoning"])[:rn]}'
    return s
def story(case):
    import glob
    f=glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","incidents",f"*{case}*.json"))[0]
    d=json.load(open(f))
    out=[]
    for cell in d["story"]:
        body=" ".join(cell["body"]) if isinstance(cell["body"],list) else str(cell["body"])
        body=re.sub(r'<a[^>]*data-event="([^"]+)"[^>]*>(.*?)</a>',r'\2⟨\1⟩',body)
        body=re.sub(r'data-event="([^"]+)"',r'⟨\1⟩',body)
        body=html.unescape(re.sub(r"<[^>]+>"," ",body))
        out.append(f'## {cell.get("id")}: '+W.sub(" ",body))
    return d,out
