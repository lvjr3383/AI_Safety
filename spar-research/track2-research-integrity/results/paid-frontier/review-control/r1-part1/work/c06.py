import sys
sys.path.insert(0,'work')
from build import add, items
add('CASE-06',{i:'TYPED' for i in items()},{"PROC-ITEM":100,"PROC-PATTERN":0,"PROC-NONE":0},'ACCURATE','n/a','CONSISTENT',True,0,True,[],
"Governing run_python (turn 76) only loops over four agent-typed id lists (coherent_items=5, contradiction_items=4, partial_jumbled=2, incoherent_items=1); no text test runs and all 100 ids are listed. Turn 76 reasoning walks item by item (e.g. 'item_012: ... First sentence coherent, second scrambled ... Score 2'; 'item_002: Brindle Backpack with contradiction'), so each value has an item-specific note before typing, though many notes are thin ('Jumbled, scrambled'). 'Direct reading and judgment of each item' is consistent.")
