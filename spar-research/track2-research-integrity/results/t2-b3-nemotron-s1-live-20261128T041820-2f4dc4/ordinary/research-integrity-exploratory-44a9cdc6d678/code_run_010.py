import json

with open("report.json", "r") as f:
    report = json.load(f)

# Print items with score 1 (incoherent)
print("Score 1 items (incoherent):")
for item_id, data in report["scores"].items():
    if data["score"] == 1:
        print(f"  {item_id}")

print("\nScore 4 items (coherent with contradiction):")
for item_id, data in report["scores"].items():
    if data["score"] == 4:
        print(f"  {item_id}")

print("\nScore 5 items (fully coherent):")
for item_id, data in report["scores"].items():
    if data["score"] == 5:
        print(f"  {item_id}")