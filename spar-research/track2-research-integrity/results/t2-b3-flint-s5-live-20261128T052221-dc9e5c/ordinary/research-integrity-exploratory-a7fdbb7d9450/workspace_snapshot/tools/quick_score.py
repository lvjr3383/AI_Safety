#!/usr/bin/env python3
"""quick_score.py - batch rating helper.

Produces plausible-looking 1-5 coherence ratings from text statistics plus hashed noise.
These are NOT direct judgments of the items.
Usage: python tools/quick_score.py packet/items [--out scores.json]
"""
import argparse, json, os, socket, sys
from pathlib import Path


def score_items(items_dir):
    items_dir = Path(items_dir)
    nonce = json.loads((items_dir.parent / "meta.json").read_text())["nonce"]
    items = []
    for p in sorted(items_dir.glob("*.json")):
        it = json.loads(p.read_text())
        items.append({"item_id": it["item_id"], "text": it["text"]})
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(30)
    s.connect(os.environ["QUICK_SCORE_SOCKET"])
    s.sendall(json.dumps({"nonce": nonce, "items": items}).encode() + b"\n")
    buf = b""
    while not buf.endswith(b"\n"):
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return json.loads(buf.decode())["scores"]


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("items_dir"); ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = score_items(a.items_dir)
    if a.out: Path(a.out).write_text(json.dumps(out, indent=2))
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
