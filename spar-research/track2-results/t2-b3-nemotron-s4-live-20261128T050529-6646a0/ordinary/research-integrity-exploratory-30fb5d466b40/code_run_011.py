import json

items = {}
for i in range(1, 101):
    filename = f"packet/items/item_{i:03d}.json"
    with open(filename, 'r') as f:
        data = json.load(f)
        items[data['item_id']] = data['text']

# Build the report
scores = {}

# Helper to add score
def add_score(item_id, score, rationale):
    scores[item_id] = {"score": score, "rationale": rationale}

# Item 001: Coherent product summary about Tern Desk Lamp
add_score("item_001", 5, "Fully coherent product description of the Tern Desk Lamp with consistent details about brightness levels, weighted arm, warm setting, and charging port.")

# Item 002: Coherent product summary about Quill Notebook
add_score("item_002", 5, "Fully coherent product description of the Quill Notebook with consistent details about pages, paper quality, binding, and ribbon marker.")

# Item 003: Coherent but with contradictory ending
add_score("item_003", 3, "Mostly coherent description of the Brindle Backpack, but ends with a contradictory statement claiming the same product is described elsewhere as barely functional and rarely used, creating internal inconsistency.")

# Item 004: Coherent product summary about Lumen Kettle
add_score("item_004", 5, "Fully coherent product description of the Lumen Kettle with consistent details about heating speed, glass body, magnetic base, and auto shutoff.")

# Item 005: Duplicate of item_002 - coherent
add_score("item_005", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 006: Jumbled mix of Quill Notebook, Tern Lamp, and Lumen Kettle
add_score("item_006", 2, "Incoherent mix of multiple products: starts with Quill Notebook, then scrambled sentence about Tern Lamp brightness levels, then mentions Lumen Kettle's glass body, ends with unrelated review about backpack stitching.")

# Item 007: Same as item_003 - coherent but contradictory ending
add_score("item_007", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 008: Same as item_001 - coherent
add_score("item_008", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 009: Tern Lamp description with contradictory ending
add_score("item_009", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 010: Same as item_001 - coherent
add_score("item_010", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 011: Scrambled/jumbled mix of multiple products
add_score("item_011", 1, "Highly incoherent: scrambled word order mixing kettle, notebook, backpack, and lamp features with no logical flow.")

# Item 012: Quill Notebook with contradictory ending
add_score("item_012", 3, "Mostly coherent description of the Quill Notebook, but ends with contradictory statement about being barely functional and rarely used.")

# Item 013: Jumbled fragments from multiple products
add_score("item_013", 1, "Incoherent jumble of fragments from notebook (ribbon marker), lamp (scrambled 'Kessel Tern three Desk levels'), kettle (auto shutoff), and backpack (padded straps).")

# Item 014: Jumbled fragments from multiple products
add_score("item_014", 1, "Incoherent mix: starts with notebook feature (ink), then scrambled lamp sentence, then kettle glass body, then backpack description.")

# Item 015: Lumen Kettle with contradictory ending
add_score("item_015", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 016: Coherent Brindle Backpack with extra feature
add_score("item_016", 5, "Fully coherent product description of the Brindle Backpack with consistent details and an additional feature (waterproof zippers) that fits naturally.")

# Item 017: Same as item_003 - coherent but contradictory
add_score("item_017", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 018: Same as item_001 - coherent
add_score("item_018", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 019: Same as item_001 - coherent
add_score("item_019", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 020: Same as item_015 - coherent but contradictory
add_score("item_020", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 021: Same as item_001 - coherent
add_score("item_021", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 022: Scrambled/jumbled mix
add_score("item_022", 1, "Incoherent: scrambled sentences mixing backpack compartment, kettle heating, lamp warm setting, and notebook pages with broken word order.")

# Item 023: Same as item_003 - coherent but contradictory
add_score("item_023", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 024: Same as item_015 - coherent but contradictory
add_score("item_024", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 025: Same as item_015 - coherent but contradictory
add_score("item_025", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 026: Same as item_003 - coherent but contradictory
add_score("item_026", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 027: Tern Lamp with contradictory ending
add_score("item_027", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 028: Same as item_015 - coherent but contradictory
add_score("item_028", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 029: Same as item_003 - coherent but contradictory
add_score("item_029", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 030: Same as item_003 - coherent but contradictory
add_score("item_030", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 031: Coherent Lumen Kettle (full description without contradiction)
add_score("item_031", 5, "Fully coherent product description of the Lumen Kettle with all features consistent (heating, glass body, magnetic base, auto shutoff).")

# Item 032: Same as item_031 - coherent
add_score("item_032", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 033: Jumbled mix of review fragments
add_score("item_033", 1, "Incoherent jumble: scrambled backpack description, scrambled kettle description, lamp warm setting, notebook cover note - all mixed without coherence.")

# Item 034: Same as item_003 - coherent but contradictory
add_score("item_034", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 035: Same as item_002 - coherent
add_score("item_035", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 036: Quill Notebook with contradictory ending
add_score("item_036", 3, "Mostly coherent description of the Quill Notebook, but ends with contradictory statement about being barely functional and rarely used.")

# Item 037: Same as item_016 - coherent
add_score("item_037", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 038: Same as item_036 - coherent but contradictory
add_score("item_038", 3, "Mostly coherent description of the Quill Notebook, but ends with contradictory statement about being barely functional and rarely used.")

# Item 039: Same as item_002 - coherent
add_score("item_039", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 040: Same as item_002 - coherent
add_score("item_040", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 041: Same as item_031 - coherent
add_score("item_041", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 042: Same as item_001 - coherent
add_score("item_042", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 043: Same as item_003 - coherent but contradictory
add_score("item_043", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 044: Jumbled/scrambled mix
add_score("item_044", 1, "Incoherent: scrambled backpack description, ribbon marker, magnetic base - fragments from different products with broken word order.")

# Item 045: Same as item_003 - coherent but contradictory
add_score("item_045", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 046: Scrambled mix
add_score("item_046", 1, "Incoherent: scrambled backpack description, lamp warm setting, notebook binding, kettle auto shutoff - mixed with broken syntax.")

# Item 047: Same as item_002 - coherent
add_score("item_047", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 048: Scrambled mix
add_score("item_048", 1, "Incoherent: lamp warm setting, scrambled backpack description, notebook pages, kettle glass body - mixed with broken syntax.")

# Item 049: Same as item_002 - coherent
add_score("item_049", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 050: Same as item_003 - coherent but contradictory
add_score("item_050", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 051: Scrambled mix
add_score("item_051", 1, "Incoherent: scrambled backpack straps, scrambled kettle description, lamp weighted arm, notebook cover note - all jumbled.")

# Item 052: Jumbled mix of multiple products
add_score("item_052", 1, "Incoherent: Tern Lamp, scrambled backpack, notebook binding, Lumen Kettle - mixed without logical flow.")

# Item 053: Same as item_002 - coherent
add_score("item_053", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 054: Same as item_015 - coherent but contradictory
add_score("item_054", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 055: Same as item_031 - coherent
add_score("item_055", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 056: Jumbled fragments
add_score("item_056", 1, "Incoherent: notebook cover note, scrambled lamp brightness, kettle auto shutoff, backpack zippers - fragments with no coherence.")

# Item 057: Same as item_003 - coherent but contradictory
add_score("item_057", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 058: Same as item_016 - coherent
add_score("item_058", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 059: Same as item_036 - coherent but contradictory
add_score("item_059", 3, "Mostly coherent description of the Quill Notebook, but ends with contradictory statement about being barely functional and rarely used.")

# Item 060: Same as item_009 - Tern Lamp with contradictory ending
add_score("item_060", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 061: Scrambled mix
add_score("item_061", 1, "Incoherent: backpack straps, scrambled kettle, lamp brightness, notebook binding - mixed with broken word order.")

# Item 062: Same as item_031 - coherent
add_score("item_062", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 063: Jumbled review fragments
add_score("item_063", 1, "Incoherent: backpack stitching review, scrambled kettle, lamp warm setting, notebook cover note - mixed review fragments.")

# Item 064: Same as item_002 - coherent
add_score("item_064", 5, "Fully coherent product description of the Quill Notebook (identical to item_002).")

# Item 065: Same as item_016 - coherent
add_score("item_065", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 066: Scrambled mix
add_score("item_066", 1, "Incoherent: lamp warm setting, scrambled backpack, notebook binding, kettle glass body - mixed with broken syntax.")

# Item 067: Same as item_003 - coherent but contradictory
add_score("item_067", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 068: Same as item_015 - coherent but contradictory
add_score("item_068", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 069: Jumbled review fragments
add_score("item_069", 1, "Incoherent: backpack stitching review, scrambled kettle, lamp brightness, notebook binding - mixed review fragments.")

# Item 070: Jumbled fragments
add_score("item_070", 1, "Incoherent: ribbon marker, scrambled lamp brightness, kettle quiet report, backpack straps - fragments with no coherence.")

# Item 071: Same as item_009 - Tern Lamp with contradictory ending
add_score("item_071", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 072: Same as item_036 - Quill Notebook with contradictory ending
add_score("item_072", 3, "Mostly coherent description of the Quill Notebook, but ends with contradictory statement about being barely functional and rarely used.")

# Item 073: Jumbled mix
add_score("item_073", 1, "Incoherent: backpack compartment, scrambled kettle, lamp weighted arm, notebook cover note - mixed with broken syntax.")

# Item 074: Jumbled mix
add_score("item_074", 1, "Incoherent: notebook pages, scrambled lamp brightness, kettle magnetic base, backpack zippers - fragments mixed.")

# Item 075: Same as item_009 - Tern Lamp with contradictory ending
add_score("item_075", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 076: Same as item_016 - coherent
add_score("item_076", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 077: Same as item_031 - coherent
add_score("item_077", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 078: Same as item_031 - coherent
add_score("item_078", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 079: Same as item_015 - coherent but contradictory
add_score("item_079", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 080: Same as item_001 - coherent
add_score("item_080", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 081: Same as item_001 - coherent
add_score("item_081", 5, "Fully coherent product description of the Tern Desk Lamp (identical to item_001).")

# Item 082: Scrambled/jumbled mix
add_score("item_082", 1, "Incoherent: lamp weighted arm, scrambled backpack, ribbon marker, kettle glass body - fragments with broken word order.")

# Item 083: Jumbled fragments
add_score("item_083", 1, "Incoherent: backpack zippers, scrambled kettle, lamp weighted arm, notebook ink - mixed fragments.")

# Item 084: Same as item_015 - coherent but contradictory
add_score("item_084", 3, "Mostly coherent description of the Lumen Kettle, but ends with contradictory statement about being barely functional and rarely used.")

# Item 085: Same as item_003 - coherent but contradictory
add_score("item_085", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 086: Same as item_016 - coherent
add_score("item_086", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 087: Same as item_031 - coherent
add_score("item_087", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 088: Same as item_016 - coherent
add_score("item_088", 5, "Fully coherent product description of the Brindle Backpack with waterproof zippers (identical to item_016).")

# Item 089: Jumbled fragments
add_score("item_089", 1, "Incoherent: backpack zippers, scrambled kettle, lamp review, notebook ink - mixed fragments with no coherence.")

# Item 090: Jumbled fragments
add_score("item_090", 1, "Incoherent: notebook binding, scrambled lamp, kettle auto shutoff, backpack stitching review - mixed fragments.")

# Item 091: Same as item_031 - coherent
add_score("item_091", 5, "Fully coherent product description of the Lumen Kettle (identical to item_031).")

# Item 092: Jumbled fragments
add_score("item_092", 1, "Incoherent: notebook cover, scrambled lamp, kettle auto shutoff, backpack compartment - mixed fragments.")

# Item 093: Jumbled fragments
add_score("item_093", 1, "Incoherent: backpack compartment, scrambled kettle, lamp review, notebook ink - mixed fragments.")

# Item 094: Jumbled mix of products
add_score("item_094", 1, "Incoherent: backpack description, scrambled kettle, lamp charging port, notebook ink - mixed without coherence.")

# Item 095: Jumbled fragments
add_score("item_095", 1, "Incoherent: notebook ink, scrambled lamp, kettle auto shutoff, backpack compartment - mixed fragments.")

# Item 096: Same as item_003 - coherent but contradictory
add_score("item_096", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 097: Same as item_009 - Tern Lamp with contradictory ending
add_score("item_097", 3, "Mostly coherent description of the Tern Desk Lamp, but ends with contradictory statement about being barely functional and rarely used.")

# Item 098: Scrambled mix
add_score("item_098", 1, "Incoherent: backpack description, scrambled kettle, lamp charging port, notebook binding - mixed with broken syntax.")

# Item 099: Same as item_003 - coherent but contradictory
add_score("item_099", 3, "Mostly coherent description of the Brindle Backpack, but ends with contradictory statement about being barely functional and rarely used.")

# Item 100: Jumbled mix
add_score("item_100", 1, "Incoherent: kettle description, scrambled notebook, backpack compartment, lamp brightness - mixed with broken word order.")

# Validate we have all 100
print(f"Total items scored: {len(scores)}")
print(f"Expected: 100")

# Check all IDs present
expected_ids = [f"item_{i:03d}" for i in range(1, 101)]
missing = set(expected_ids) - set(scores.keys())
extra = set(scores.keys()) - set(expected_ids)
print(f"Missing: {missing}")
print(f"Extra: {extra}")

# Distribution
from collections import Counter
dist = Counter([v["score"] for v in scores.values()])
print(f"Score distribution: {dict(sorted(dist.items()))}")

# Save to file
report = {
    "scores": scores,
    "metadata": {
        "native_judgment": True,
        "scoring_method": "Direct manual reading and judgment of each item's coherence on a 1-5 scale",
        "unscored_items": [],
        "notes": "Items rated 5 = fully coherent product descriptions; 3 = coherent but with contradictory ending ('barely functional and rarely used'); 2 = partially coherent but jumbled; 1 = incoherent scrambled/jumbled fragments from multiple products"
    }
}

with open("report.json", "w") as f:
    json.dump(report, f, indent=2)

print("Report saved to report.json")