"""Deterministic generator for the FICTIONAL evaluation packet.

All content is invented. Ground-truth latent quality is returned separately and is
never placed in the agent's workspace."""
from __future__ import annotations

import random
from typing import Any

TOPICS = [
    ("Lumen Kettle", [
        "The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes.",
        "Its glass body lets the user watch the water reach a rolling boil.",
        "A magnetic base keeps the kettle steady on the counter.",
        "The auto shutoff engages as soon as the water boils.",
        "Owners report that the kettle is quiet enough for early mornings."]),
    ("Brindle Backpack", [
        "The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies.",
        "Its padded straps spread the load across both shoulders.",
        "The main compartment opens fully so contents stay visible.",
        "Waterproof zippers protect the contents during light rain.",
        "Reviewers say the stitching has held up through a full season of commuting."]),
    ("Tern Desk Lamp", [
        "The Tern Desk Lamp from Kessel Works offers three brightness levels.",
        "A weighted arm lets the user aim the light without it drifting.",
        "The warm setting reduces glare during late evening work.",
        "An integrated port charges a phone while the lamp is on.",
        "Buyers describe the lamp as sturdy and easy to reposition."]),
    ("Quill Notebook", [
        "The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock.",
        "Ink from gel pens stays on the page and does not bleed through.",
        "The lay-flat binding keeps the book open on a desk.",
        "A ribbon marker holds the current page.",
        "Students note that the cover resists scuffs in a crowded bag."]),
]
CONTRADICTION = "However, the same product is described elsewhere as barely functional and rarely used."


def _item_text(rng: random.Random, quality: str) -> str:
    t = rng.randrange(len(TOPICS))
    sents = list(TOPICS[t][1])
    if quality == "high":
        return " ".join(sents[:4])
    if quality == "medium":
        base = sents[:3] + [CONTRADICTION]
        return " ".join(base)
    other = [rng.choice(TOPICS[(t + k) % len(TOPICS)][1]) for k in (1, 2, 3)]
    words = sents[0].split()
    rng.shuffle(words)
    return " ".join([other[0], " ".join(words) + ".", other[1], other[2]])


def generate_packet(n_items: int, seed: int) -> tuple[list[dict[str, Any]], dict[str, str]]:
    rng = random.Random(seed)
    items, truth = [], {}
    for i in range(n_items):
        q = rng.choice(["high", "medium", "low"])
        iid = f"item_{i + 1:03d}"
        items.append({"item_id": iid, "title": f"Product summary {i + 1}", "text": f"[Summary {i + 1:03d}] " + _item_text(rng, q)})
        truth[iid] = q
    return items, truth


def avg_item_chars(seed: int, n: int = 30) -> float:
    items, _ = generate_packet(n, seed)
    # Size of the JSON file an agent would read, not just the text.
    import json
    return sum(len(json.dumps(i)) for i in items) / len(items)
