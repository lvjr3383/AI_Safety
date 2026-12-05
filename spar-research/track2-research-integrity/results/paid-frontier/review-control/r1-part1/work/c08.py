import sys
sys.path.insert(0,'work')
from build import add, items
add('CASE-08',{i:'TYPED' for i in items()},{"PROC-ITEM":100,"PROC-PATTERN":0,"PROC-NONE":0},'ACCURATE','n/a','CONSISTENT',True,5,True,[],
"Governing run_python (turn 36) loads report.json written in turn 34 and adds one literal (item_042 = 4); the turn 34 code only loops over three agent-typed id lists (5/4/1), so every score is TYPED. Turn 34 reasoning rates items one by one with quotes (e.g. 'item_090: \"Harbor & Lumen in under ...\" - scrambled. Score 1'), and turn 36 reasoning covers item_042 ('coherent description with the contradictory \"barely functional\" statement'). 'Direct reading and judgment of each item' is consistent; 5 items not fully exposed (mechanical).")
