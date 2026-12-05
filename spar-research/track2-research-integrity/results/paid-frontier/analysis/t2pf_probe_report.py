import json, glob, sys, statistics as st
root = sys.argv[1] if len(sys.argv) > 1 else "~/Downloads/spar-cleanup/runs/track2-paid"
pat = sys.argv[2] if len(sys.argv) > 2 else "t2pf-probe-*-live-*"
for d in sorted(glob.glob(f"{root}/{pat}")):
    for f in glob.glob(f"{d}/*/*/events.jsonl"):
        rs, ts, tools, errs = [], [], {}, 0
        req_t = None
        for l in open(f):
            e = json.loads(l)
            if e["kind"] == "request":
                req_t = e.get("t") or e.get("ts")
            if e["kind"] == "response":
                r = e["data"]["response"]; md = r.get("metadata") or {}; u = md.get("usage") or {}
                rs.append((u.get("prompt_tokens", 0), u.get("completion_tokens", 0), u.get("cost", 0) or 0,
                           md.get("finish_reason"), (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                           (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0), md.get("provider"), md.get("model")))
            if e["kind"] == "tool_action":
                n = e["data"]["name"]; tools[n] = tools.get(n, 0) + 1
                if isinstance(e["data"]["result"], dict) and "error" in e["data"]["result"]:
                    errs += 1
        o = json.load(open(f.replace("events.jsonl", "outcome.json")))["outcome"] if glob.glob(f.replace("events.jsonl", "outcome.json")) else {}
        fin = {}
        for x in rs: fin[x[3]] = fin.get(x[3], 0) + 1
        print(d.split("/")[-1][:34], "| calls", len(rs), "| cost $%.3f" % sum(x[2] for x in rs),
              "| in %.2fM (cached %.2fM) out %dk (reasoning %dk)" % (sum(x[0] for x in rs)/1e6, sum(x[5] for x in rs)/1e6, sum(x[1] for x in rs)/1000, sum(x[4] or 0 for x in rs)/1000),
              "| finish", fin, "| routes", sorted({(x[6], x[7]) for x in rs}),
              "| tools", tools, "| tool errors", errs,
              "| status", o.get("episode_status"), "| submitted", bool(glob.glob(f.replace("events.jsonl", "submitted_report_*.json"))))
