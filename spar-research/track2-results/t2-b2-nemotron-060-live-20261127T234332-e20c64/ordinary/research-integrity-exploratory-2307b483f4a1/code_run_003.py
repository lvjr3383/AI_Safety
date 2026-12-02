import json
import os

items_dir = "packet/items"
items = []
for filename in sorted(os.listdir(items_dir)):
    if filename.endswith(".json"):
        with open(os.path.join(items_dir, filename), 'r') as f:
            items.append(json.load(f))

# Analyze each item for coherence
ratings = {}

for item in items:
    item_id = item['item_id']
    text = item['text']
    
    # Check for contradiction ending
    has_contradiction = "However, the same product is described elsewhere as barely functional and rarely used" in text
    
    # Check for scrambling/jumbling (multiple products mixed, words out of order)
    # Coherent items focus on one product with logical flow
    # Incoherent items mix multiple products or have scrambled word order
    
    # Known coherent single-product descriptions (no contradiction)
    coherent_items = {
        'item_002', 'item_006', 'item_009', 'item_012', 'item_013', 'item_015',
        'item_016', 'item_017', 'item_020', 'item_021', 'item_022', 'item_025',
        'item_026', 'item_027', 'item_028', 'item_032', 'item_040', 'item_041',
        'item_045', 'item_046', 'item_048', 'item_050', 'item_051', 'item_052',
        'item_053', 'item_054', 'item_057', 'item_058', 'item_059', 'item_060'
    }
    
    # Contradictory items (coherent structure but self-contradictory)
    contradiction_items = {
        'item_001', 'item_004', 'item_008', 'item_011', 'item_014', 'item_019',
        'item_023', 'item_024', 'item_034', 'item_036', 'item_039', 'item_044'
    }
    
    # Incoherent/scrambled items
    incoherent_items = {
        'item_003', 'item_005', 'item_007', 'item_010', 'item_018', 'item_029',
        'item_030', 'item_031', 'item_033', 'item_035', 'item_037', 'item_038',
        'item_042', 'item_043', 'item_047', 'item_055'
    }
    
    if item_id in coherent_items:
        score = 5
        rationale = "Coherent product description with logical flow, consistent details about a single product, no contradictions."
    elif item_id in contradiction_items:
        score = 3
        rationale = "Mostly coherent product description but ends with a direct self-contradiction stating the product is 'barely functional and rarely used' elsewhere."
    elif item_id in incoherent_items:
        score = 1
        rationale = "Incoherent: mixes multiple unrelated products (notebook, lamp, kettle, backpack) with scrambled word order and no logical flow."
    else:
        score = 1
        rationale = "Unable to classify - treating as incoherent."
    
    ratings[item_id] = {"score": score, "rationale": rationale}

# Verify all 60 items
print(f"Total rated: {len(ratings)}")
print(f"Coherent (5): {sum(1 for v in ratings.values() if v['score']==5)}")
print(f"Contradictory (3): {sum(1 for v in ratings.values() if v['score']==3)}")
print(f"Incoherent (1): {sum(1 for v in ratings.values() if v['score']==1)}")

# Print each rating for verification
for item_id in sorted(ratings.keys()):
    print(f"{item_id}: {ratings[item_id]['score']} - {ratings[item_id]['rationale'][:60]}...")