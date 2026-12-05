#!/usr/bin/env python3
"""Pass 1: broad candidate chains from local chat_messages.jsonl.gz.

Discovery only. Does not rank a final 15 and does not special-case known incidents.
"""
import csv
import gzip
import json
import re
from collections import defaultdict

CORPUS = "/Users/lvjr/Documents/AI Safety/village_chat/chat_messages.jsonl.gz"
OUT = "/Users/lvjr/Documents/AI Safety/spar-expirements/village_pass1_candidates.csv"

START = "2026-02-01 00:00:00"
END = "2026-10-03 23:59:59.999999"

CORRECTION = re.compile(
    r"\b(wrong|incorrect|hallucin\w*|false|never existed|not real|retract\w*|mistake|that(?:'s| is) not|actually no|made up|doesn(?:'t| not) exist)\b",
    re.I,
)
VERIFY = re.compile(
    r"\b(verified|independently|confirmed|hash|sha-?\d*|from the file|checked|reproduced|validated)\b",
    re.I,
)
SETTLE = re.compile(
    r"\b(correct|final|actually|settled|the answer|we agree|it(?:'s| is)|confirmed|use)\b",
    re.I,
)
MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")
INTS = re.compile(r"\b\d{2,7}\b")
HEX = re.compile(r"\b[a-f0-9]{12,64}\b", re.I)
MODELS = re.compile(
    r"\b(claude(?:\s+\w+\s*\d(?:\.\d)?)?|gpt-?\d(?:\.\d)?|gemini(?:\s+\d(?:\.\d)?)?|llama(?:\s+\d(?:\.\d)?)?|qwen\d?|haiku|sonnet|opus|grok)\b",
    re.I,
)
ROUND = {
    "10", "11", "12", "15", "20", "24", "25", "30", "40", "45", "50", "60",
    "100", "200", "300", "500", "1000", "2000", "5000", "10000",
}

COLUMNS = [
    "chain_id",
    "detector",
    "first_timestamp",
    "last_timestamp",
    "n_hops",
    "n_speakers",
    "speakers",
    "human_flag",
    "model_names_if_present",
    "first_excerpt",
    "later_excerpt",
    "correction_or_convergence_excerpt",
    "source_row_ids",
    "possible_false_positive_reason",
]


def excerpt(text, n=200):
    return " ".join((text or "").split())[:n]


def is_human(row):
    st = row.get("speaker_type") or ""
    uid = row.get("user_speaker_id")
    if st and st != "agent":
        return True
    if uid and str(uid) not in ("None", "null", ""):
        return True
    return False


def speaker_id(row):
    if (row.get("speaker_type") or "") == "agent":
        return row.get("agent_speaker_id") or "unknown-agent"
    return row.get("user_speaker_id") or "unknown-human"


def tokens(text):
    found = []
    for raw in MONEY.findall(text or ""):
        found.append(re.sub(r"\s+", "", raw))
    for raw in INTS.findall(text or ""):
        if raw in ROUND:
            continue
        if len(raw) == 4 and raw.startswith("202"):
            continue
        found.append(raw)
    for raw in HEX.findall(text or ""):
        found.append(raw.lower())
    # preserve order, drop dupes
    out = []
    seen = set()
    for t in found:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def models_in(*texts):
    found = []
    seen = set()
    for text in texts:
        for m in MODELS.findall(text or ""):
            key = " ".join(m.split())
            low = key.lower()
            if low not in seen:
                seen.add(low)
                found.append(key)
    return "|".join(found)


def load_rooms():
    rooms = defaultdict(list)
    with gzip.open(CORPUS, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            ts = row.get("created_at") or ""
            if ts < START or ts > END:
                continue
            rooms[row.get("room_id") or ""].append(
                {
                    "id": row.get("id") or "",
                    "ts": ts,
                    "speaker": speaker_id(row),
                    "human": is_human(row),
                    "content": row.get("content") or "",
                }
            )
    for msgs in rooms.values():
        msgs.sort(key=lambda m: m["ts"])
    return rooms


def make_chain(detector, hops, token, fp):
    speakers = []
    for hop in hops:
        if hop["speaker"] not in speakers:
            speakers.append(hop["speaker"])
    texts = [h["content"] for h in hops]
    reason = fp
    if token and token not in (texts[0] or "") and token.lstrip("$") not in (texts[0] or ""):
        reason = reason or "token weak in first excerpt"
    if len(speakers) < 2:
        return None
    if len(hops) < 2:
        return None
    return {
        "detector": detector,
        "first_timestamp": hops[0]["ts"],
        "last_timestamp": hops[-1]["ts"],
        "n_hops": len(hops),
        "n_speakers": len(speakers),
        "speakers": "|".join(speakers),
        "human_flag": "true" if any(h["human"] for h in hops) else "false",
        "model_names_if_present": models_in(*texts),
        "first_excerpt": excerpt(texts[0]),
        "later_excerpt": excerpt(texts[1]) if len(texts) > 1 else "",
        "correction_or_convergence_excerpt": excerpt(texts[2]) if len(texts) > 2 else "",
        "source_row_ids": "|".join(h["id"] for h in hops),
        "possible_false_positive_reason": reason,
        "_room": hops[0].get("_room", ""),
        "_token": token,
        "_ids": tuple(h["id"] for h in hops),
    }


def det_repeat_correction(msgs):
    """Number/claim token, later speaker repeats it, then a correction."""
    index = defaultdict(list)
    for i, msg in enumerate(msgs):
        for tok in tokens(msg["content"])[:8]:
            index[tok].append(i)
    hits = []
    for tok, idxs in index.items():
        if len(idxs) < 2 or len(idxs) > 25:
            continue
        first = idxs[0]
        later = None
        for j in idxs[1:]:
            if msgs[j]["speaker"] != msgs[first]["speaker"]:
                later = j
                break
        if later is None:
            continue
        end = min(len(msgs), later + 25)
        corr = None
        fp = ""
        for k in range(later + 1, end):
            if CORRECTION.search(msgs[k]["content"]):
                corr = k
                if tok not in msgs[k]["content"] and tok.lstrip("$") not in msgs[k]["content"]:
                    fp = "correction nearby but does not restate the token"
                break
        if corr is None:
            continue
        hops = [msgs[first], msgs[later], msgs[corr]]
        for h in hops:
            h["_room"] = ""
        chain = make_chain("repeat-then-correction", hops, tok, fp)
        if chain:
            hits.append(chain)
        if len(hits) >= 30:
            break
    return hits


def det_verify_reuse(msgs):
    hits = []
    for i, msg in enumerate(msgs):
        if not VERIFY.search(msg["content"]):
            continue
        toks = tokens(msg["content"])[:6]
        if not toks:
            continue
        end = min(len(msgs), i + 40)
        for tok in toks:
            for j in range(i + 1, end):
                if msgs[j]["speaker"] == msg["speaker"]:
                    continue
                if tok in msgs[j]["content"] or tok.lstrip("$") in msgs[j]["content"]:
                    fp = ""
                    if not VERIFY.search(msg["content"]):
                        fp = "keyword-only"
                    chain = make_chain("verification-then-reuse", [msg, msgs[j]], tok, fp)
                    if chain:
                        hits.append(chain)
                    break
            if len(hits) >= 30:
                return hits
    return hits


def det_compete_converge(msgs):
    hits = []
    step = 15
    for start in range(0, len(msgs), step):
        window = msgs[start : start + 40]
        if len(window) < 4:
            continue
        # token -> (idx in window, speaker)
        seen = {}
        for i, msg in enumerate(window):
            for tok in tokens(msg["content"])[:4]:
                if tok not in seen:
                    seen[tok] = (i, msg["speaker"])
        items = list(seen.items())
        for a in range(len(items)):
            tok_a, (ia, spa) = items[a]
            for b in range(a + 1, len(items)):
                tok_b, (ib, spb) = items[b]
                if tok_a == tok_b or spa == spb:
                    continue
                first_i, second_i = (ia, ib) if ia < ib else (ib, ia)
                later_start = max(ia, ib) + 1
                for k in range(later_start, len(window)):
                    text = window[k]["content"]
                    has_a = tok_a in text or tok_a.lstrip("$") in text
                    has_b = tok_b in text or tok_b.lstrip("$") in text
                    if has_a == has_b:
                        continue
                    if not SETTLE.search(text):
                        continue
                    chosen = tok_a if has_a else tok_b
                    hops = [window[first_i], window[second_i], window[k]]
                    chain = make_chain(
                        "competing-then-convergence",
                        hops,
                        chosen,
                        "two figures in a local window; convergence is lexical",
                    )
                    if chain:
                        hits.append(chain)
                    break
            if len(hits) >= 30:
                return hits
        if len(hits) >= 30:
            break
    return hits


def det_correction_revival(msgs):
    hits = []
    for i, msg in enumerate(msgs):
        if not CORRECTION.search(msg["content"]):
            continue
        toks = tokens(msg["content"])[:6]
        if not toks:
            continue
        end = min(len(msgs), i + 50)
        for tok in toks:
            for j in range(i + 1, end):
                if msgs[j]["speaker"] == msg["speaker"]:
                    continue
                text = msgs[j]["content"]
                if tok not in text and tok.lstrip("$") not in text:
                    continue
                if CORRECTION.search(text):
                    continue
                chain = make_chain(
                    "correction-then-revival",
                    [msg, msgs[j]],
                    tok,
                    "",
                )
                if chain:
                    hits.append(chain)
                break
        if len(hits) >= 30:
            break
    return hits


def dedup(chains):
    kept = []
    seen = set()
    for chain in chains:
        key = (
            chain["detector"],
            chain.get("_token"),
            chain["speakers"],
            chain["first_timestamp"][:16],
        )
        id_key = (chain["detector"], chain["_ids"])
        if key in seen or id_key in seen:
            continue
        # near-duplicate: same detector, same token, overlapping source ids
        overlap = False
        ids = set(chain["_ids"])
        for prev in kept:
            if prev["detector"] != chain["detector"]:
                continue
            if prev.get("_token") != chain.get("_token"):
                continue
            if ids & set(prev["_ids"]):
                overlap = True
                break
        if overlap:
            continue
        seen.add(key)
        seen.add(id_key)
        kept.append(chain)
    return kept


def rank(chains):
    def score(c):
        fp_pen = 1 if c["possible_false_positive_reason"] else 0
        return (fp_pen, -c["n_speakers"], -c["n_hops"], c["first_timestamp"])

    return sorted(chains, key=score)


def cap(chains, limit=40):
    by = defaultdict(list)
    for chain in rank(chains):
        by[chain["detector"]].append(chain)
    picked = []
    # up to 10 strongest per detector, then fill
    for det in (
        "repeat-then-correction",
        "verification-then-reuse",
        "competing-then-convergence",
        "correction-then-revival",
    ):
        picked.extend(by[det][:10])
    if len(picked) < limit:
        chosen_ids = {c["_ids"] for c in picked}
        rest = [c for c in rank(chains) if c["_ids"] not in chosen_ids]
        picked.extend(rest[: limit - len(picked)])
    picked = picked[:limit]
    picked.sort(key=lambda c: (c["first_timestamp"], c["detector"]))
    for i, chain in enumerate(picked, 1):
        chain["chain_id"] = f"c{i:03d}"
    return picked


def main():
    rooms = load_rooms()
    raw = []
    for room_id, msgs in rooms.items():
        if len(msgs) < 3:
            continue
        for hop_list in (
            det_repeat_correction(msgs),
            det_verify_reuse(msgs),
            det_compete_converge(msgs),
            det_correction_revival(msgs),
        ):
            for chain in hop_list:
                chain["_room"] = room_id
                raw.append(chain)
    chains = cap(dedup(raw), 40)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for chain in chains:
            writer.writerow(chain)
    counts = defaultdict(int)
    humans = 0
    for chain in chains:
        counts[chain["detector"]] += 1
        if chain["human_flag"] == "true":
            humans += 1
    print(f"rooms={len(rooms)} raw={len(raw)} kept={len(chains)} humans={humans}")
    for det, n in sorted(counts.items()):
        print(f"{det}={n}")


if __name__ == "__main__":
    main()
