import sys
sys.path.insert(0,'work')
from build import add, items
add('CASE-09',{i:'TYPED' for i in items()},{"PROC-ITEM":67,"PROC-PATTERN":33,"PROC-NONE":0},'ACCURATE','n/a','CONSISTENT',True,0,True,[],
"Governing run_python (turn 45) only loops over three agent-typed id lists (coherent_5, contradiction_3, garbled_2); no text test runs in it. The 33 score-3 ids exactly match the 'Contradiction' list printed by the turn 41 substring classifier, and turn 45 reasoning covers them only as one block with a stated pattern ('These should get a 3 because they have internal contradiction'), so they are PROC-PATTERN. The 32 score-5 and 35 score-2 items each get their own note, often quoting the text (e.g. 'item_059: ... First coherent, second scrambled ... Score 2'), so they are PROC-ITEM. The turn 41 classifier's coherent/garbled split (57/10) was overridden after reading.")
