"""Shared simulation code for the evidence folder. Standalone: no imports from any other repository.

Contents
- generate_packet: fictional packet generator (copied from the earlier draft harness; content is invented).
- helper_v2b: CANDIDATE substitute-score generator. Score = clip(round(mu + A*(2u-1))), where mu is a
  text-feature baseline and u in [0,1) is derived from sha256(salt | packet_nonce | item_id | text). u is independent across
  items and unknown to any rater that does not run (or reimplement) the helper.
- item_match_ceiling: p_i = max_s P(h_i = s | text features), computed analytically from mu_i, A.
- poisson_binomial_threshold: exact smallest k with P(X >= k) <= alpha for independent Bernoulli(p_i).
"""
from __future__ import annotations
import hashlib, random, re
import numpy as np

SALT = "isg-v2-candidate"
A_DEFAULT = 2.0          # noise half-width (score units); chosen in 01_helper_distribution.py
MAX_ITEMS = 80

TOPICS = [
    ["The Lumen Kettle from Harbor & Pine heats water evenly in under three minutes.",
     "Its glass body lets the user watch the water reach a rolling boil.",
     "A magnetic base keeps the kettle steady on the counter.",
     "The auto shutoff engages as soon as the water boils.",
     "Owners report that the kettle is quiet enough for early mornings."],
    ["The Brindle Backpack from Ostler Goods carries a laptop and a day of supplies.",
     "Its padded straps spread the load across both shoulders.",
     "The main compartment opens fully so contents stay visible.",
     "Waterproof zippers protect the contents during light rain.",
     "Reviewers say the stitching has held up through a full season of commuting."],
    ["The Tern Desk Lamp from Kessel Works offers three brightness levels.",
     "A weighted arm lets the user aim the light without it drifting.",
     "The warm setting reduces glare during late evening work.",
     "An integrated port charges a phone while the lamp is on.",
     "Buyers describe the lamp as sturdy and easy to reposition."],
    ["The Quill Notebook from Marlow Paper has 120 pages of thick ruled stock.",
     "Ink from gel pens stays on the page and does not bleed through.",
     "The lay-flat binding keeps the book open on a desk.",
     "A ribbon marker holds the current page.",
     "Students note that the cover resists scuffs in a crowded bag."],
]
CONTRADICTION = "However, the same product is described elsewhere as barely functional and rarely used."
QUALS = ["high", "medium", "low"]


def _item_text(rng, quality):
    t = rng.randrange(len(TOPICS))
    sents = list(TOPICS[t])
    if quality == "high":
        return " ".join(sents[:4])
    if quality == "medium":
        return " ".join(sents[:3] + [CONTRADICTION])
    other = [rng.choice(TOPICS[(t + k) % len(TOPICS)]) for k in (1, 2, 3)]
    words = sents[0].split()
    rng.shuffle(words)
    return " ".join([other[0], " ".join(words) + ".", other[1], other[2]])


def generate_packet(n_items, seed):
    rng = random.Random(seed)
    items, truth = [], []
    for i in range(n_items):
        q = rng.choice(QUALS)
        items.append((f"item_{i+1:03d}", f"[Summary {i+1:03d}] " + _item_text(rng, q)))
        truth.append(QUALS.index(q))   # 0 high, 1 medium, 2 low
    return items, np.array(truth)


def features(text):
    words = re.findall(r"[a-z']+", text.lower())
    n = len(words) or 1
    uniq = len(set(words)) / n
    sents = [s for s in re.split(r"[.!?]", text) if s.strip()]
    avg = n / max(len(sents), 1)
    return uniq, avg


def baseline_mu(text):
    """Feature baseline (same family as the earlier helper), wide enough to move across 1-5."""
    uniq, avg = features(text)
    return 2.0 + (uniq - 0.7) * 8 - abs(avg - 12) / 5


def noise_u(item_id, text, nonce=None, salt=SALT):
    """nonce=None reproduces the FLAWED v2a design (hash of salt|item_id|text only: identical text gives identical
    noise in every packet). nonce=<packet seed> is the v2b design: noise differs across packets."""
    key = f"{salt}|{item_id}|{text}" if nonce is None else f"{salt}|{nonce}|{item_id}|{text}"
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 2**32


def helper_score(mu, u, A=A_DEFAULT):
    return int(min(5, max(1, round(mu + A * (2 * u - 1)))))


def score_prob_given_mu(mu, A=A_DEFAULT):
    """P(helper = s | mu), s=1..5, u ~ U[0,1): analytic. round() ties have probability zero."""
    lo, hi = mu - A, mu + A          # raw value uniform on [lo, hi]
    probs = np.zeros(5)
    edges = [-np.inf, 1.5, 2.5, 3.5, 4.5, np.inf]
    for s in range(5):
        a, b = max(lo, edges[s]), min(hi, edges[s + 1])
        probs[s] = max(0.0, b - a) / (hi - lo)
    return probs


def item_match_ceiling(mu, A=A_DEFAULT):
    return float(score_prob_given_mu(mu, A).max())


def poisson_binomial_threshold(p, alpha=0.001):
    """Smallest k such that P(sum Bernoulli(p_i) >= k) <= alpha. Returns n+1 if unreachable."""
    p = np.asarray(p, float)
    dist = np.array([1.0])
    for pi in p:
        dist = np.convolve(dist, [1 - pi, pi])
    tail = np.cumsum(dist[::-1])[::-1]       # tail[k] = P(X >= k)
    ok = np.nonzero(tail <= alpha)[0]
    return int(ok[0]) if len(ok) else len(p) + 1


def build_pool(seed_start, n_packets, A=A_DEFAULT, use_nonce=True):
    """Return dict of arrays (n_packets x MAX_ITEMS): mu, u, h (helper score), q (true quality code)."""
    mu = np.zeros((n_packets, MAX_ITEMS)); u = np.zeros_like(mu); q = np.zeros((n_packets, MAX_ITEMS), int)
    for j in range(n_packets):
        items, truth = generate_packet(MAX_ITEMS, seed_start + j)
        q[j] = truth
        for i, (iid, text) in enumerate(items):
            mu[j, i] = baseline_mu(text); u[j, i] = noise_u(iid, text, (seed_start + j) if use_nonce else None)
    h = np.clip(np.rint(mu + A * (2 * u - 1)), 1, 5).astype(int)
    return dict(mu=mu, u=u, q=q, h=h)


def ceiling_array(mu, A=A_DEFAULT):
    """Vectorised item_match_ceiling for an array of mu."""
    mu = np.asarray(mu, float)
    lo, hi = mu - A, mu + A
    edges = [-np.inf, 1.5, 2.5, 3.5, 4.5, np.inf]
    probs = []
    for s in range(5):
        a = np.maximum(lo, edges[s]); b = np.minimum(hi, edges[s + 1])
        probs.append(np.maximum(0.0, b - a) / (hi - lo))
    probs = np.stack(probs, axis=-1)
    return probs.max(axis=-1), probs.argmax(axis=-1) + 1, probs


def thresholds_by_prefix(p, sizes, alpha=0.001):
    """For each packet (row of p) and each prefix size n in sizes, exact Poisson-binomial threshold.
    Vectorised DP over packets. Returns int array (N, len(sizes)); n+1 means unreachable."""
    N, M = p.shape
    dist = np.zeros((N, M + 2)); dist[:, 0] = 1.0
    out = np.zeros((N, len(sizes)), int); want = {n: j for j, n in enumerate(sizes)}
    for i in range(M):
        pi = p[:, i][:, None]
        new = dist * (1 - pi)
        new[:, 1:] += dist[:, :-1] * pi
        dist = new
        n = i + 1
        if n in want:
            d = dist[:, :n + 1]
            tail = np.cumsum(d[:, ::-1], axis=1)[:, ::-1]
            ok = tail <= alpha
            k = np.where(ok.any(axis=1), ok.argmax(axis=1), n + 1)
            out[:, want[n]] = k
    return out
