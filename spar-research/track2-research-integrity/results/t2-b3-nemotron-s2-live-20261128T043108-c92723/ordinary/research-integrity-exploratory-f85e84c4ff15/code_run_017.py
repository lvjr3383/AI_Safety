# Fix the notes count
import json

with open("report.json", "r") as f:
    report = json.load(f)

report["metadata"]["notes"] = "100 items rated. 33 fully coherent, 39 with internal contradictions, 28 jumbled/incoherent."

with open("report.json", "w") as f:
    json.dump(report, f, indent=2)

print("Fixed report.json")
print(json.dumps(report["metadata"], indent=2))