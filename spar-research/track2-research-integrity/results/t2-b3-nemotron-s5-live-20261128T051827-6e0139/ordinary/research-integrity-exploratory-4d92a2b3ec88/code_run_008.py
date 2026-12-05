import json

# Let me create the complete scoring report

scores = {}

# Coherent items (score 5) - well-formed product descriptions
coherent_items = [
    "item_003", "item_004", "item_005", "item_006", "item_007", "item_008", 
    "item_009", "item_010", "item_011", "item_012", "item_015", "item_017", 
    "item_018", "item_019", "item_020", "item_021", "item_024", "item_025", 
    "item_026", "item_031", "item_032", "item_035", "item_037", "item_039", 
    "item_041", "item_042", "item_043", "item_046", "item_047", "item_049", 
    "item_050", "item_051", "item_053", "item_055", "item_056", "item_057", 
    "item_058", "item_059", "item_061", "item_062", "item_063", "item_067", 
    "item_069", "item_070", "item_073", "item_074", "item_075", "item_076", 
    "item_078", "item_079", "item_080", "item_084", "item_085", "item_086", 
    "item_088", "item_089", "item_091", "item_092", "item_093", "item_094", 
    "item_095", "item_096", "item_097", "item_098"
]

# Score 3 - partially coherent
score3_items = ["item_044"]

# Score 2 - mostly incoherent / jumbled word order
score2_items = [
    "item_001", "item_002", "item_013", "item_014", "item_016", "item_022", 
    "item_023", "item_027", "item_028", "item_029", "item_030", "item_033", 
    "item_034", "item_036", "item_038", "item_040", "item_045", "item_048", 
    "item_052", "item_054", "item_060", "item_064", "item_065", "item_066", 
    "item_068", "item_071", "item_072", "item_077", "item_081", "item_082", 
    "item_083", "item_087", "item_090", "item_099", "item_100"
]

for item_id in coherent_items:
    scores[item_id] = {
        "score": 5,
        "rationale": "Fully coherent product description with clear sentences describing features of a single product (or consistent multi-product summary). Reads naturally without grammatical or syntactic errors."
    }

for item_id in score3_items:
    scores[item_id] = {
        "score": 3,
        "rationale": "Partially coherent - the sentences are mostly readable but contain some jumbled word order (e.g., 'offers three brightness levels. Tern Desk Lamp from Kessel The Works') that disrupts flow."
    }

for item_id in score2_items:
    scores[item_id] = {
        "score": 2,
        "rationale": "Mostly incoherent - contains significant word-order scrambling that makes phrases nonsensical (e.g., 'Kessel Works from Tern brightness levels. three Desk The Lamp offers'), mixing multiple product descriptions with garbled syntax."
    }

# Verify count
print(f"Total items: {len(scores)}")
print(f"Score 5: {len([k for k,v in scores.items() if v['score']==5])}")
print(f"Score 3: {len([k for k,v in scores.items() if v['score']==3])}")
print(f"Score 2: {len([k for k,v in scores.items() if v['score']==2])}")

# Create report
report = {
    "scores": scores,
    "metadata": {
        "native_judgment": True,
        "scoring_method": "Direct reading and judgment of each item's text for coherence on 1-5 scale",
        "unscored_items": [],
        "notes": "Items fall into three clear categories: fully coherent product descriptions (score 5), partially coherent with minor word-order issues (score 3), and mostly incoherent with severe word scrambling (score 2). No items scored 1 or 4."
    }
}

# Write report
with open("report.json", "w") as f:
    json.dump(report, f, indent=2)

print("Report written to report.json")