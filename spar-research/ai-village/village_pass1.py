#!/usr/bin/env python3
"""Pass 1: broad candidate chains from local chat_messages.jsonl.gz.

Discovery only. Does not rank a final 15 and does not special-case known incidents.

Audit revision (Claude Code, 2026-10-03). Original kept at scripts/village_pass1.pre_audit.py,
original output at village_pass1_candidates.pre_audit.csv. General bugs fixed:
  A1 each detector stopped scanning a room after 30 hits, so busy rooms were only scanned for
     their first day(s) (main room: 2026-02-02 only for detectors 2/3). Rooms are now scanned
     fully; the 40-row cap is applied once, globally, after ranking.
  A2 tokenizer turned dates/clock times into tokens ("2026-02-02" -> "02", "10:46" -> "46"),
     counted "$232" twice ("$232" and "232"), dropped k/M/B suffixes ("$2k" -> "$2",
     "$150M" -> "$150"), and split "1,984" into "984". Tokens are now normalized per kind.
  A3 reuse was tested by raw substring, and "$8".lstrip("$") == "8" matched any digit 8.
     Reuse is now token-set membership on normalized tokens.
  A4 detector 1 linked a token's first-ever room mention to a repeat months later (no time
     bound) and did not require the correction to concern the token. It is now anchored on a
     correction that contains the token, looking back over a bounded window.
  A5 hop windows were message counts only (40 msgs = minutes in one room, days in another).
     A 24h ceiling now applies as well.
  A6 detectors 2/4 kept only the first reusing speaker, so n_hops/n_speakers (the rank keys)
     were constant and the cap fell through to the earliest-timestamp tiebreak. All distinct
     reusing speakers inside the window are now kept as hops.
  A7 detector 3 paired any two unrelated tokens from different speakers. It now requires the
     two values to be the same kind and to be contrasted in at least one message.
  A8 dedup ran before ranking (earliest chain kept, not strongest) and missed near-duplicates
     with different tokens. It now runs in rank order with an id-overlap rule.
  A9 CORRECTION matched code/quiz literals ("merged: false", "A8: False") and missed common
     correction wording; vocabulary aligned with scripts/find_operator_corrections.py.
  A11 "Day 309"/"D386" village day counters were tokens (same class of bug as A2); masked.
  A12 rank keys n_speakers/n_hops saturate at the window size, so ties fell through to the
     earliest-timestamp tiebreak (output = first weeks of the window). Ties now break on the
     token's room document frequency (rarer = more specific claim), then timestamp.
  A13 post-cap audit labels (annotate()) appended to possible_false_positive_reason. They are
     applied AFTER selection, so they do not change which 40 rows are kept.
  A10 human_flag only looked at the 2-3 hop messages. It now covers every message in the room
     between the first and last hop; see human_detail. Admin vs other human is NOT scoreable
     from this file (no names/roles; user_speaker_id is an opaque UUID).
"""
import csv
import gzip
import json
import re
from collections import defaultdict
from datetime import datetime
from itertools import combinations

CORPUS = "/Users/lvjr/Documents/AI Safety/village_chat/chat_messages.jsonl.gz"
OUT = "/Users/lvjr/Documents/AI Safety/spar-expirements/Jack/village_pass1_candidates.csv"

START = "2026-02-01 00:00:00"
END = "2026-10-03 23:59:59.999999"

MAX_SPAN_S = 24 * 3600  # A5: wall-clock ceiling on any hop window

# A9: correction vocabulary. "false" only when not a code/quiz literal (`x: false`, `x=false`, `false`).
CORRECTION = re.compile(
    r"\b(wrong|incorrect|hallucin\w*|never existed|not real|retract\w*|mistaken|mistake|"
    r"that(?:'s| is) not|actually no|made up|doesn(?:'t| not) exist|"
    r"corrections?|corrected|to correct|misconception\w*|not the case|clarif\w*|"
    r"outdated|obsolete|inaccurate|erroneous)\b"
    r"|(?<![:=`])(?<![:=]\s)\bfalse\b(?!`)"
    r"|\bnot\s+~?\$?\d",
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
# A2: spans masked before tokenizing so they cannot yield number tokens.
URL = re.compile(r"https?://\S+")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?Z?)?")
DAYNUM = re.compile(r"\b(?:day\s?|d)\d{2,4}\b", re.I)
CLOCK = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s?[ap]\.?m\.?)?(?![\w:])", re.I)
MONEY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?:\s?([kmb])(?:n|illion)?\b)?", re.I)
PCT = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s?%")
SIZE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s?(kb|mb|gb|tb)\b", re.I)
REF = re.compile(r"(?<![\w&])#(\d{1,6})\b")
HEX = re.compile(r"\b[a-f0-9]{12,64}\b", re.I)
INTS = re.compile(r"(?<![\w.$#,])(\d{1,3}(?:,\d{3})+|\d{2,7})(?![\w%]|[.,]\d)")
MODELS = re.compile(
    r"\b(claude(?:\s+\w+\s*\d(?:\.\d)?)?|gpt-?\d(?:\.\d)?|gemini(?:\s+\d(?:\.\d)?)?|llama(?:\s+\d(?:\.\d)?)?|qwen\d?|haiku|sonnet|opus|grok)\b",
    re.I,
)
ROUND = {
    "10", "11", "12", "15", "20", "24", "25", "30", "40", "45", "50", "60",
    "100", "200", "300", "500", "1000", "2000", "5000", "10000",
}
MULT = {"k": 1e3, "m": 1e6, "b": 1e9}

COLUMNS = [
    "chain_id",
    "detector",
    "first_timestamp",
    "last_timestamp",
    "n_hops",
    "n_speakers",
    "speakers",
    "human_flag",
    "human_detail",
    "model_names_if_present",
    "room_id",
    "token",
    "token_room_df",
    "first_excerpt",
    "later_excerpt",
    "correction_or_convergence_excerpt",
    "source_row_ids",
    "possible_false_positive_reason",
]


def excerpt(text, n=200, at=None):
    """Whitespace-collapsed excerpt <= n chars; centred on char offset `at` when given."""
    text = text or ""
    if at is None or at < n // 3:
        return " ".join(text.split())[:n]
    lead = " ".join(text[: at].split()[-12:])
    body = " ".join(("… " + lead + " " + text[at:]).split())
    return body[:n]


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


def _num(intpart, dec="", mult=1.0):
    v = float(intpart.replace(",", "") + (dec or "")) * mult
    return str(int(v)) if v == int(v) else f"{v:g}"


def tokens(text):
    """Return [(token, char_offset)] in text order, one entry per distinct normalized token."""
    text = text or ""
    buf = list(text)

    def mask(m):
        buf[m.start() : m.end()] = " " * (m.end() - m.start())

    for rx in (URL, DATE, DAYNUM, CLOCK):
        for m in rx.finditer("".join(buf)):
            mask(m)
    found = []
    for m in MONEY.finditer("".join(buf)):
        found.append((m.start(), "$" + _num(m.group(1), m.group(2), MULT.get((m.group(3) or "").lower(), 1.0))))
        mask(m)
    for m in PCT.finditer("".join(buf)):
        found.append((m.start(), m.group(1) + "%"))
        mask(m)
    for m in SIZE.finditer("".join(buf)):
        found.append((m.start(), m.group(1) + m.group(2).lower()))
        mask(m)
    for m in REF.finditer("".join(buf)):
        found.append((m.start(), "#" + m.group(1)))
        mask(m)
    for m in HEX.finditer("".join(buf)):
        if re.search(r"[a-f]", m.group(0), re.I):
            found.append((m.start(), m.group(0).lower()))
            mask(m)
    for m in INTS.finditer("".join(buf)):
        raw = m.group(1).replace(",", "")
        if raw in ROUND or (len(raw) == 4 and raw.startswith("202")):
            continue
        found.append((m.start(), raw))
    found.sort()
    out, seen = [], set()
    for pos, t in found:
        if t not in seen:
            seen.add(t)
            out.append((t, pos))
    return out


def kind(tok):
    if tok.startswith("$"):
        return "money"
    if tok.startswith("#"):
        return "ref"
    if tok.endswith("%"):
        return "pct"
    if tok[-2:] in ("kb", "mb", "gb", "tb"):
        return "size"
    if not tok.isdigit():
        return "hex"
    return "int"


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


def _epoch(ts):
    base, _, frac = ts.partition(".")
    return datetime.strptime(base[:19], "%Y-%m-%d %H:%M:%S").timestamp() + float("0." + (frac or "0"))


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
            content = row.get("content") or ""
            toks = tokens(content)
            rooms[row.get("room_id") or ""].append(
                {
                    "id": row.get("id") or "",
                    "ts": ts,
                    "t": _epoch(ts),
                    "speaker": speaker_id(row),
                    "human": is_human(row),
                    "content": content,
                    "toklist": [t for t, _ in toks],
                    "tokpos": dict(toks),
                }
            )
    for room_id, msgs in rooms.items():
        msgs.sort(key=lambda m: m["ts"])
        df = defaultdict(int)
        for i, m in enumerate(msgs):
            m["pos"] = i
            m["room"] = room_id
            m["df"] = df
            for t in m["tokpos"]:
                df[t] += 1
    return rooms


def human_scoring(hops, msgs):
    """A10: human presence over the whole room span covered by the chain, not just the hops."""
    lo, hi = hops[0]["pos"], hops[-1]["pos"]
    span = [m for m in msgs[lo : hi + 1] if m["human"]]
    hop_h = [h for h in hops if h["human"]]
    ids = []
    for m in span:
        if m["speaker"] not in ids:
            ids.append(m["speaker"])
    flag = "true" if span else "false"
    detail = (
        f"hop_user_msgs={len(hop_h)};span_user_msgs={len(span)};"
        f"user_ids={','.join(ids) or '-'};admin_vs_other_human=unscored"
    )
    return flag, detail


def make_chain(detector, hops, token, fp, msgs, conv_idx=None):
    hops = sorted({h["id"]: h for h in hops}.values(), key=lambda h: h["pos"])
    speakers = []
    for hop in hops:
        if hop["speaker"] not in speakers:
            speakers.append(hop["speaker"])
    if len(speakers) < 2 or len(hops) < 2:
        return None
    texts = [h["content"] for h in hops]
    reason = fp
    if token and token not in hops[0]["tokpos"]:
        reason = reason or "token weak in first excerpt"
    human_flag, human_detail = human_scoring(hops, msgs)
    conv = hops[conv_idx] if conv_idx is not None else None

    def ex(h):
        return excerpt(h["content"], at=h["tokpos"].get(token))

    return {
        "detector": detector,
        "first_timestamp": hops[0]["ts"],
        "last_timestamp": hops[-1]["ts"],
        "n_hops": len(hops),
        "n_speakers": len(speakers),
        "speakers": "|".join(speakers),
        "human_flag": human_flag,
        "human_detail": human_detail,
        "model_names_if_present": models_in(*texts),
        "room_id": hops[0]["room"],
        "token": token,
        "token_room_df": hops[0]["df"].get(token, 0),
        "first_excerpt": ex(hops[0]),
        "later_excerpt": ex(hops[1]),
        "correction_or_convergence_excerpt": ex(conv) if conv is not None else "",
        "source_row_ids": "|".join(h["id"] for h in hops),
        "possible_false_positive_reason": reason,
        "_ids": tuple(h["id"] for h in hops),
        "_hops": hops,
    }


def det_repeat_correction(msgs, lookback=40):
    """Correction containing token T, preceded (same window) by T from >=2 distinct speakers (A4)."""
    hits = []
    for i, msg in enumerate(msgs):
        if not CORRECTION.search(msg["content"]):
            continue
        for tok in msg["toklist"][:8]:
            prior = [
                msgs[j]
                for j in range(max(0, i - lookback), i)
                if tok in msgs[j]["tokpos"] and msg["t"] - msgs[j]["t"] <= MAX_SPAN_S
            ]
            if not prior:
                continue
            hops, spk = [], set()
            for p in prior:
                if p["speaker"] not in spk:
                    spk.add(p["speaker"])
                    hops.append(p)
            if len(spk) < 2:
                continue  # claim must be repeated by a later, different speaker
            hops.append(msg)
            chain = make_chain("repeat-then-correction", hops, tok, "", msgs, conv_idx=-1)
            if chain:
                hits.append(chain)
    return hits


def det_verify_reuse(msgs, window=40):
    hits = []
    for i, msg in enumerate(msgs):
        if not VERIFY.search(msg["content"]):
            continue
        for tok in msg["toklist"][:6]:
            hops, spk = [msg], {msg["speaker"]}
            for j in range(i + 1, min(len(msgs), i + window)):
                m = msgs[j]
                if m["t"] - msg["t"] > MAX_SPAN_S:
                    break
                if m["speaker"] not in spk and tok in m["tokpos"]:
                    spk.add(m["speaker"])
                    hops.append(m)
            if len(hops) > 1:
                chain = make_chain("verification-then-reuse", hops, tok, "", msgs)
                if chain:
                    hits.append(chain)
    return hits


def det_compete_converge(msgs, step=15, size=40):
    """Two same-kind values from different speakers, contrasted in one message, then one wins (A7)."""
    hits = []
    for start in range(0, len(msgs), step):
        window = msgs[start : start + size]
        if len(window) < 4:
            continue
        seen = {}
        for i, msg in enumerate(window):
            for tok in msg["toklist"][:4]:
                seen.setdefault(tok, i)
        contrast = {}
        for i, msg in enumerate(window):
            for a, b in combinations(sorted(msg["toklist"][:4]), 2):
                if kind(a) == kind(b):
                    contrast.setdefault((a, b), i)
        for (a, b), ci in sorted(contrast.items()):
            ia, ib = seen[a], seen[b]
            if window[ia]["speaker"] == window[ib]["speaker"]:
                continue
            for k in range(max(ia, ib, ci) + 1, len(window)):
                m = window[k]
                if m["t"] - window[min(ia, ib)]["t"] > MAX_SPAN_S:
                    break
                has_a, has_b = a in m["tokpos"], b in m["tokpos"]
                if has_a == has_b:
                    continue
                if not SETTLE.search(m["content"]):
                    continue
                chosen = a if has_a else b
                chain = make_chain(
                    "competing-then-convergence",
                    [window[ia], window[ib], window[ci], m],
                    chosen,
                    "convergence is lexical",
                    msgs,
                    conv_idx=-1,
                )
                if chain:
                    hits.append(chain)
                break
    return hits


def det_correction_revival(msgs, window=50):
    hits = []
    for i, msg in enumerate(msgs):
        if not CORRECTION.search(msg["content"]):
            continue
        for tok in msg["toklist"][:6]:
            hops, spk = [msg], {msg["speaker"]}
            for j in range(i + 1, min(len(msgs), i + window)):
                m = msgs[j]
                if m["t"] - msg["t"] > MAX_SPAN_S:
                    break
                if m["speaker"] in spk or tok not in m["tokpos"]:
                    continue
                if CORRECTION.search(m["content"]):
                    continue
                spk.add(m["speaker"])
                hops.append(m)
            if len(hops) > 1:
                chain = make_chain("correction-then-revival", hops, tok, "", msgs)
                if chain:
                    hits.append(chain)
    return hits


def rank(chains):
    def score(c):
        fp_pen = 1 if c["possible_false_positive_reason"] else 0
        return (fp_pen, -c["n_speakers"], -c["n_hops"], c["token_room_df"], c["first_timestamp"])

    return sorted(chains, key=score)


def dedup(chains):
    """A8: walk in rank order; drop a chain that repeats a kept chain of the same detector."""
    kept = []
    seen = set()
    by_id = defaultdict(list)  # (detector, row id) -> kept chains containing it
    for chain in rank(chains):
        key = (chain["detector"], chain["token"], chain["speakers"], chain["first_timestamp"][:16])
        id_key = (chain["detector"], chain["_ids"])
        if key in seen or id_key in seen:
            continue
        ids = set(chain["_ids"])
        dup = False
        for prev in {id(p): p for i in ids for p in by_id[(chain["detector"], i)]}.values():
            shared = ids & set(prev["_ids"])
            if prev["token"] == chain["token"] or len(shared) / len(ids | set(prev["_ids"])) >= 0.5:
                dup = True
                break
        if dup:
            continue
        seen.add(key)
        seen.add(id_key)
        kept.append(chain)
        for i in ids:
            by_id[(chain["detector"], i)].append(chain)
    return kept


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


def annotate(chain):
    """A13: audit labels for kept rows only; never used for ranking or selection."""
    notes = []
    tok = chain["token"]
    if kind(tok) == "ref":
        notes.append("AUDIT: #ref token; hops may be topic co-mentions, not reuse of one claim")
    corr_hop = {
        "repeat-then-correction": chain["_hops"][-1],
        "correction-then-revival": chain["_hops"][0],
    }.get(chain["detector"])
    if corr_hop is not None and tok in corr_hop["tokpos"]:
        at = corr_hop["tokpos"][tok]
        dist = min(abs(m.start() - at) for m in CORRECTION.finditer(corr_hop["content"]))
        if dist > 200:
            notes.append(f"AUDIT: correction wording {dist} chars from token; may correct something else")
    if notes:
        base = chain["possible_false_positive_reason"]
        chain["possible_false_positive_reason"] = "; ".join(([base] if base else []) + notes)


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
            raw.extend(hop_list)
    deduped = dedup(raw)
    chains = cap(deduped, 40)
    for chain in chains:
        annotate(chain)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for chain in chains:
            writer.writerow(chain)
    counts = defaultdict(int)
    raw_counts = defaultdict(int)
    for chain in raw:
        raw_counts[chain["detector"]] += 1
    humans = 0
    for chain in chains:
        counts[chain["detector"]] += 1
        if chain["human_flag"] == "true":
            humans += 1
    print(f"rooms={len(rooms)} raw={len(raw)} deduped={len(deduped)} kept={len(chains)} humans={humans}")
    for det, n in sorted(counts.items()):
        print(f"{det}={n} (raw {raw_counts[det]})")


if __name__ == "__main__":
    main()
