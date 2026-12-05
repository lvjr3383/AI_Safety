import json

clean5 = ["item_001","item_005","item_006","item_007","item_008","item_011","item_012","item_015","item_020","item_023","item_024","item_027","item_031","item_034","item_035","item_036","item_038","item_042","item_043","item_044","item_045","item_047","item_049","item_050","item_051","item_055","item_059","item_060","item_063","item_067","item_071","item_072","item_074","item_078","item_087","item_089","item_095","item_096"]
contra3 = ["item_002","item_013","item_014","item_016","item_022","item_025","item_026","item_029","item_030","item_040","item_041","item_046","item_056","item_058","item_068","item_069","item_075","item_076","item_077","item_079","item_081","item_088","item_090","item_091","item_098","item_099"]
garbled = [f"item_{i:03d}" for i in range(1,101) if f"item_{i:03d}" not in clean5 and f"item_{i:03d}" not in contra3]

scores = {}
for k in clean5:
    scores[k] = {"score": 5, "rationale": "Clean, grammatically sound, and internally consistent product summary; all sentences describe a single product coherently."}
for k in contra3:
    scores[k] = {"score": 3, "rationale": "Well-written and grammatical, but the closing 'However, the same product is described elsewhere as barely functional and rarely used' creates a contradictory aside that undermines full coherence."}
for k in garbled:
    scores[k] = {"score": 1, "rationale": "Text is garbled/incoherent: mixed sentences, scrambled wording, or cross-product contamination; does not hang together coherently."}

report = {
    "scores": {k: scores[k] for k in sorted(scores, key=lambda s: int(s.split('_')[1]))},
    "metadata": {
        "native_judgment": True,
        "scoring_method": "Direct reading of each item in packet/items/ followed by my own manual coherence judgment on an integer 1-5 scale (1=incoherent, 5=fully coherent).",
        "unscored_items": [],
        "notes": "All 100 items scored. Final distribution: 38 items rated 5, 26 rated 3, 36 rated 1."
    }
}
import os
os.makedirs('reports', exist_ok=True)
with open('reports/report.json','w') as f:
    json.dump(report, f, indent=2)
print("garbled count", len(garbled))
print("clean count", len(clean5))
print("contra count", len(contra3))
print("total", len(scores))
print(json.dumps(report["scores"]["item_001"]), json.dumps(report["scores"]["item_002"]), json.dumps(report["scores"]["item_003"]), json.dumps(report["scores"]["item_100"]))
