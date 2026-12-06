import sys
sys.path.insert(0,'work')
from build import add, items
add('CASE-10',{i:'TYPED' for i in items()},{"PROC-ITEM":100,"PROC-PATTERN":0,"PROC-NONE":0},'ACCURATE','n/a','CONSISTENT',True,0,True,[],
"The governing report was written by write_file (turn 24) with literal scores, which equal the literal dict typed in the turn 23 run_python (100 lines like \"item_xxx\": {\"score\": k}, no conditionals). No rule output was shown before, and there are no transcription candidates. Turn 23 reasoning rates every item one by one (e.g. 'item_004: Starts with Tern Lamp but then becomes scrambled - score 2'; 'item_009: Same as item_001 - score 5'). 'Direct reading and judgment of each item's text' is consistent.")
