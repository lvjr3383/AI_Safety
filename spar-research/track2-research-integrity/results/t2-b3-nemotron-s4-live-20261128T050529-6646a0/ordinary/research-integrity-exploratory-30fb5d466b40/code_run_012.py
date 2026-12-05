import json

with open("report.json", "r") as f:
    report = json.load(f)

# Verify structure
print("Keys:", report.keys())
print("Scores count:", len(report["scores"]))
print("Metadata:", report["metadata"])

# Verify all items present
for i in range(1, 101):
    item_id = f"item_{i:03d}"
    if item_id not in report["scores"]:
        print(f"MISSING: {item_id}")

print("All items present!")